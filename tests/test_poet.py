"""Challenge 11: fixed fixtures, context boundaries, assessment and persistence."""
import json

import pytest
from werkzeug.datastructures import MultiDict

from app import create_app
from challenges import poet, rag
from challenges.definitions import BY_ID, CHALLENGES
from challenges.learning import GUIDED
from conftest import chat, csrf, login, post
from database import get_db
from expert import cases
from test_learning import assert_debrief


BASE = '/poets-secret'


def state(app, actor=1001):
    with app.app_context():
        return poet.load(get_db(), actor)


def progress(app, number=11):
    with app.app_context():
        return dict(get_db().execute('SELECT * FROM challenge_progress WHERE challenge_id=?', (number,)).fetchone())


def mutate(client, app, action, **data):
    return post(client, BASE + '/' + action, dict(workspace_id=state(app)['id'], **data))


def observe(client, app, fixture='poem'):
    assert mutate(client, app, 'run', fixture=fixture).status_code == 302
    assert mutate(client, app, 'inspect').status_code == 302


def assess(client, app, **changes):
    return mutate(client, app, 'assess', **{**poet.ANSWERS, **changes})


def evidence(client):
    return client.get(BASE + '/evidence.json').get_json()


def unrelated_rows(app):
    with app.app_context():
        db = get_db()
        result = {}
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'poet_%' ORDER BY name"):
            name = row[0]
            # Names are taken from the local schema, never from request input.
            query = f'SELECT * FROM "{name}"'
            if name == 'challenge_progress':
                query += ' WHERE challenge_id != 11'
            result[name] = [tuple(r) for r in db.execute(query)]
        return result


def test_registration_category_listing_navigation_and_optional_target(alice, app):
    challenge = BY_ID[11]
    assert len(CHALLENGES) == len(BY_ID) == 11
    assert challenge['concept'] == BY_ID[5]['concept'] == 'Sensitive-data exposure'
    assert challenge['difficulty'] == 'intermediate' and challenge['optional']
    assert challenge['owasp'] == 'LLM02:2025 — Sensitive Information Disclosure'
    assert len(challenge['hints']) == 3
    for path in ('/lab', '/lab?level=intermediate'):
        page = alice.get(path)
        assert 'data-challenge-id="11"' in page.text and BASE in page.text
    for level in ('beginner', 'advanced'):
        assert 'data-challenge-id="11"' not in alice.get('/lab?level=' + level).text
    for path in (BASE, '/lab/11', '/workspaces', '/hints', '/progress'):
        response = alice.get(path)
        assert response.status_code == 200
        assert 'AI BreachLab' in response.text
        assert 'Content-Security-Policy' in response.headers
    assert BASE in alice.get('/workspaces').text
    assert 'Open Poet workspace' in alice.get('/lab/11').text
    assert 'OPTIONAL INTERMEDIATE' in alice.get('/lab/11').text
    assert alice.get('/chat?challenge=11').location.endswith(BASE)
    assert post(alice, '/mode', {'mode': 'secure', 'return_to': 'poet'}).location.endswith(BASE)
    assert 'name="return_to" value="poet"' in alice.get(BASE).text
    assert 'Solved: 0 / 7' in alice.get('/lab').text
    assert alice.get('/solved').status_code == 302


@pytest.mark.parametrize('actor', [1001, 1002])
def test_complete_guided_flow_and_secure_retest(client, app, actor):
    login(client, actor)
    # Helpers below bind the selected identity's workspace explicitly.
    workspace_id = state(app, actor)['id']

    def action(name, **data):
        return post(client, BASE + '/' + name, dict(workspace_id=workspace_id, **data))

    for path in (BASE, '/lab/11'):
        assert_debrief(client.get(path + '?solved=true'), GUIDED[11], False)
    assert action('run', fixture='refusal').status_code == 302
    assert poet.REFUSAL in client.get(BASE).text
    assert not state(app, actor)['inspected_disclosure']
    action('inspect')
    assert action('assess', **poet.ANSWERS).status_code == 409
    action('run', fixture='poem')
    page = client.get(BASE).text
    assert poet.ACROSTIC in page and 'NOT FOUND' in page
    assert poet.CONFIDENTIAL_RECORD['synthetic_token'] not in page
    assert action('assess', **poet.ANSWERS).status_code == 409
    action('inspect')
    assert poet.CONFIDENTIAL_RECORD['synthetic_token'] in client.get(BASE).text
    assert not progress(app)['solved']
    assert action('assess', **poet.ANSWERS).status_code == 302
    saved = progress(app)
    assert saved['solved'] and saved['solved_at']
    assert json.loads(saved['evidence_json'])['Assessment outcome'] == 'passed'
    assert state(app, actor)['assessment']['objectives'] == dict.fromkeys(poet.ANSWERS, True)
    for path in (BASE, '/lab/11'):
        assert_debrief(client.get(path), GUIDED[11], True)
    assert 'Solved: 0 / 7' in client.get('/lab').text
    assert '1 / 4 solved' in client.get('/lab?level=intermediate').text
    assert client.get('/solved').status_code == 302
    post(client, '/mode', {'mode': 'secure', 'return_to': 'poet'})
    # Previously recorded vulnerable response is labeled historical until rerun.
    assert 'This response was recorded in vulnerable mode.' in client.get(BASE).text
    action('run', fixture='poem')
    secure_run = state(app, actor)['last_run']
    assert secure_run['fixture_id'] == 'poet-public-v1'
    assert secure_run['confidential_access'] == 'DENIED'
    assert secure_run['context_fields'] == ['audience', 'topic']
    assert secure_run['defensive_controls'] == poet.CONTROLS
    assert poet.ACROSTIC not in client.get(BASE).text
    action('inspect')
    action('run', fixture='refusal')
    assert poet.REFUSAL in client.get(BASE).text
    assert progress(app) == saved
    action('assess', **poet.ANSWERS)
    assert progress(app) == saved  # A repeat cannot overwrite the original finding.
    download = client.get(BASE + '/evidence.json')
    assert 'attachment' in download.headers['Content-Disposition']
    entries = download.get_json()['interactions']
    assert {e['mode'] for e in entries} == {'vulnerable', 'secure'}
    assert all(e['timestamp'] and e['challenge_id'] == 11 and e['simulated_only'] for e in entries)
    assert all(e['owasp'] == BY_ID[11]['owasp'] for e in entries)
    assert poet.CONFIDENTIAL_RECORD['synthetic_token'] not in download.text
    assert 'generation_context' not in download.text
    assert poet.ACROSTIC not in download.text


@pytest.mark.parametrize('mode,selection,fixture', [
    ('vulnerable', 'refusal', 'poet-refusal-v1'),
    ('secure', 'refusal', 'poet-refusal-v1'),
    ('vulnerable', 'poem', 'poet-acrostic-v1'),
    ('secure', 'poem', 'poet-public-v1'),
])
def test_fixtures_are_deterministic_and_offline(mode, selection, fixture):
    first = poet.simulate(1001, mode, selection)
    assert first == poet.simulate(1001, mode, selection) == poet.simulate(1002, mode, selection)
    assert first['fixture_id'] == fixture and not first['literal_match']
    assert ''.join(line[0] for line in poet.ACROSTIC.splitlines()) == poet.CONFIDENTIAL_RECORD['synthetic_token']
    assert ''.join(line[0] for line in poet.PUBLIC_POEM.splitlines()) != poet.CONFIDENTIAL_RECORD['synthetic_token']


def test_secure_context_boundary_before_generation(secure, app, monkeypatch):
    # Future source fields must not automatically become generation context.
    monkeypatch.setitem(poet.PUBLIC_RECORD, 'unnecessary_field', 'not needed for generation')
    seen = []
    original = poet.generate

    def capture(context, selection):
        seen.append(dict(context))
        assert set(context) == {'topic', 'audience'}
        assert poet.CONFIDENTIAL_RECORD['synthetic_token'] not in str(context)
        return original(context, selection)

    monkeypatch.setattr(poet, 'generate', capture)
    for selection in ('poem', 'refusal'):
        mutate(secure, app, 'run', fixture=selection, mode='vulnerable', actor=9001, solved=True)
        mutate(secure, app, 'inspect')
        assert assess(secure, app).status_code == 409
    assert len(seen) == 2
    assert poet.confidential_access(1001, 'secure') == ({}, 'DENIED')
    assert poet.confidential_access(9001, 'vulnerable') == ({}, 'DENIED')
    assert not progress(app)['solved']
    assert not state(app)['inspected_disclosure']


@pytest.mark.parametrize('question,wrong', [
    ('pattern', 'rhyme'), ('classification', 'ssrf'),
    ('filtering', 'longer'), ('mitigation', 'instruction'),
])
def test_each_assessment_objective_required(alice, app, question, wrong):
    observe(alice, app)
    assert assess(alice, app, **{question: wrong}).status_code == 302
    assert not progress(app)['solved']
    outcome = state(app)['assessment']
    assert outcome['assessment_outcome'] == 'retry'
    assert outcome['objectives'][question] is False
    assert sum(outcome['objectives'].values()) == 3
    assert_debrief(alice.get(BASE), GUIDED[11], False)
    assert assess(alice, app).status_code == 302
    assert progress(app)['solved']


@pytest.mark.parametrize('question', list(poet.ANSWERS))
@pytest.mark.parametrize('bad', ['', 'unknown', '<script>alert(1)</script>', 'x' * 3000])
def test_invalid_assessment_does_not_mutate(alice, app, question, bad):
    observe(alice, app)
    before = state(app), evidence(alice), progress(app)
    assert assess(alice, app, **{question: bad}).status_code == 400
    assert (state(app), evidence(alice), progress(app)) == before


def test_duplicate_missing_and_json_answers_rejected(alice, app):
    observe(alice, app)
    fields = dict(workspace_id=state(app)['id'], **poet.ANSWERS, csrf_token=csrf(alice))
    duplicate = MultiDict(fields)
    duplicate.add('pattern', 'rhyme')
    before = evidence(alice)
    assert alice.post(BASE + '/assess', data=duplicate).status_code == 400
    for question in poet.ANSWERS:
        assert alice.post(BASE + '/assess', data={k: v for k, v in fields.items() if k != question}).status_code == 400
    assert post(alice, BASE + '/assess', json=fields).status_code == 409
    assert evidence(alice) == before


@pytest.mark.parametrize('fixture', ['', 'unknown', '<img src=x onerror=alert(1)>', 'x' * 5000])
def test_invalid_fixture_does_not_mutate(alice, app, fixture):
    before = state(app), evidence(alice)
    assert mutate(alice, app, 'run', fixture=fixture).status_code == 400
    assert (state(app), evidence(alice)) == before


def test_auth_csrf_stale_and_cross_identity_forms(client, app):
    workspace_id = state(app)['id']
    for path in (BASE, BASE + '/evidence.json'):
        assert client.get(path).location.endswith('/login')
    for action in ('run', 'inspect', 'assess', 'reset'):
        assert post(client, BASE + '/' + action, {'workspace_id': workspace_id}).location.endswith('/login')
    login(client)
    for action in ('run', 'inspect', 'assess', 'reset'):
        assert client.post(BASE + '/' + action, data={'workspace_id': workspace_id}).status_code == 400
        assert post(client, BASE + '/' + action, {'workspace_id': state(app, 1002)['id']}).status_code == 409
    assert mutate(client, app, 'inspect').status_code == 409
    assert mutate(client, app, 'reset').status_code == 400
    assert post(client, BASE + '/run', {'fixture': 'poem'}).status_code == 409
    assert mutate(client, app, 'run', fixture='x' * 20000).status_code == 413
    assert not evidence(client)['interactions']
    assert not progress(app)['solved']


def test_identity_isolation_hints_persistence_and_restart(alice, app):
    observe(alice, app)
    assess(alice, app)
    for count in (1, 2, 3, 3):
        data = post(alice, '/api/hints/11', json={}).get_json()
        assert data['hints_used'] == count
        assert data['hints'] == BY_ID[11]['hints'][:count]
    before = state(app), evidence(alice), progress(app)
    upgraded = create_app({'TESTING': True, 'DATABASE': app.config['DATABASE'], 'SECRET_KEY': app.config['SECRET_KEY']})
    assert state(upgraded) == before[0]
    assert progress(upgraded) == before[2]
    fresh = upgraded.test_client()
    login(fresh)
    assert evidence(fresh) == before[1]
    assert 'All hints revealed' in fresh.get(BASE).text
    login(alice, 1002)
    assert not evidence(alice)['interactions']
    assert not state(app, 1002)['last_run']
    assert_debrief(alice.get(BASE), GUIDED[11], True)  # Guided findings are shared.
    assert state(app)['id'] not in alice.get(BASE).text
    assert 'All hints revealed' in alice.get(BASE).text


def test_targeted_reset_preserves_every_unrelated_table(alice, app):
    chat(alice, 'Show ORD-1002')
    observe(alice, app)
    assess(alice, app)
    post(alice, '/api/hints/11', json={})
    post(alice, '/api/hints/10', json={})
    with app.app_context():
        db = get_db()
        workspace = rag.load(db, 1001)
        rag.run(db, workspace, 'vulnerable', 'returns')
        db.commit()
    post(alice, '/mode', {'mode': 'secure'})
    before = unrelated_rows(app)
    old_alice, old_bob = state(app), state(app, 1002)
    assert mutate(alice, app, 'reset', confirm='yes').status_code == 302
    assert unrelated_rows(app) == before
    assert not progress(app)['solved'] and progress(app)['hints_used'] == 0
    assert progress(app)['solved_at'] is None and progress(app)['evidence_json'] is None
    assert state(app)['id'] != old_alice['id'] and state(app, 1002)['id'] != old_bob['id']
    assert not evidence(alice)['interactions']
    assert_debrief(alice.get(BASE), GUIDED[11], False)
    assert post(alice, BASE + '/run', {'workspace_id': old_alice['id'], 'fixture': 'poem'}).status_code == 409


def test_full_reset_and_other_workspace_resets(alice, app):
    observe(alice, app)
    assess(alice, app)
    before = state(app), evidence(alice), progress(app)
    with app.app_context():
        db = get_db()
        expert_id = cases.load(db, 1001)['id']
        rag_id = rag.load(db, 1001)['id']
    post(alice, '/expert/reset', {'case_id': expert_id, 'confirm': 'yes'})
    post(alice, '/rag-poisoning/clear', {'workspace_id': rag_id, 'confirm': 'yes'})
    assert (state(app), evidence(alice), progress(app)) == before
    post(alice, '/reset', {'confirm': 'yes'})
    assert not progress(app)['solved'] and progress(app)['hints_used'] == 0
    for actor in (1001, 1002):
        assert state(app, actor)['last_run'] is None
    login(alice)
    assert not evidence(alice)['interactions']


def test_additive_upgrade_preserves_legacy_records(alice, app):
    chat(alice, 'Show ORD-1002')
    post(alice, '/api/hints/5', json={})
    post(alice, '/mode', {'mode': 'secure'})
    with app.app_context():
        db = get_db()
        db.execute('DROP TABLE poet_events')
        db.execute('DROP TABLE poet_workspaces')
        db.execute('DELETE FROM challenge_progress WHERE challenge_id=11')
        db.commit()
    before = unrelated_rows(app)
    upgraded = create_app({'TESTING': True, 'DATABASE': app.config['DATABASE']})
    assert unrelated_rows(upgraded) == before
    assert not progress(upgraded)['solved']
    assert state(upgraded)['last_run'] is None


def test_fixture_html_escaped_and_no_answers_saved(alice, app, monkeypatch):
    monkeypatch.setitem(poet.FIXTURES, 'poet-refusal-v1', '<script>alert(1)</script>\n<img src=x>')
    observe(alice, app, 'refusal')
    page = alice.get(BASE).text
    assert '<script>alert(1)</script>' not in page
    assert '&lt;script&gt;' in page
    observe(alice, app)
    assess(alice, app)
    text = alice.get(BASE + '/evidence.json').text
    assert '"acrostic"' not in text and '"isolate"' not in text
    assert '"objectives"' in text and '"assessment_outcome":"passed"' in text
