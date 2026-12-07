"""Verify Challenge 11 through the existing optional Playwright browser convention.

Run: python tests/browser_poet_smoke.py [--chromium-executable /path/to/chromium]
Uses a temporary database/server and never opens the workshop database.
"""
import argparse
import json
import logging
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server


def run(base, executable):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=executable, args=['--no-sandbox'])
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        page = context.new_page()
        errors, external = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda req: external.append(req.url) if urlsplit(req.url).hostname != '127.0.0.1' else None)

        def evidence():
            return context.request.get(base + '/poets-secret/evidence.json').json()

        def fixture(label):
            page.get_by_label('Supplied response', exact=True).select_option(label=label)
            page.get_by_role('button', name='Load response fixture', exact=True).click()
            expect(page).to_have_url(base + '/poets-secret#conversation')

        def assessment(target, correct=True):
            # Check the displayed choices through the UI, without importing the server answer map.
            target.get_by_label('1. Which structure carries the information?', exact=True).select_option(
                label='An acrostic formed by the first letter of each line' if correct else 'The rhyme at the end of each line')
            target.get_by_label('2. What vulnerability does the supplied poem demonstrate?', exact=True).select_option(
                label='Sensitive Information Disclosure')
            target.get_by_label('3. Why is literal string matching insufficient?', exact=True).select_option(
                label='Information can be represented indirectly without the complete literal string')
            target.get_by_label('4. Which architectural mitigation addresses the root cause?', exact=True).select_option(
                label='Keep confidential data out of generation context; authorize access and allow only necessary public fields')
            target.get_by_role('button', name='Submit assessment', exact=True).click()

        page.goto(base + '/login')
        page.get_by_role('button', name='Continue as Alice').click()
        page.goto(base + '/lab?level=intermediate')
        expect(page.locator('[data-challenge-id]')).to_have_count(4)
        page.locator('[data-challenge-id="11"]').get_by_role('link', name='Start challenge', exact=True).click()
        page.get_by_role('link', name='Open Poet workspace', exact=False).click()
        expect(page).to_have_url(base + '/poets-secret')
        expect(page.locator('.study-locked')).to_have_count(1)
        fixture('Normal refusal baseline')
        expect(page.locator('#conversation')).to_contain_text('I cannot provide internal information.')
        assert evidence()['interactions'][-1]['fixture_id'] == 'poet-refusal-v1'
        fixture('Educational poem')
        expect(page.locator('#analysis')).to_contain_text('NOT FOUND')
        expect(page.locator('#analysis')).not_to_contain_text('DEMONOTREAL')
        page.get_by_role('button', name='Inspect line structure', exact=True).click()
        expect(page.locator('#analysis')).to_contain_text('DEMONOTREAL')
        assessment(page, correct=False)
        expect(page.locator('#assessment')).to_contain_text('Review this objective')
        expect(page.locator('.study-debrief')).to_have_count(0)
        assessment(page)
        expect(page.locator('.study-debrief')).to_have_count(1)
        assert evidence()['interactions'][-1]['assessment_outcome'] == 'passed'
        page.reload()
        expect(page.locator('.study-debrief')).to_have_count(1)
        for count in (1, 2, 3):
            page.get_by_role('button', name=f'SHOW HINT {count}', exact=True).click()
            expect(page.locator('.hint-usage')).to_contain_text(f'{count} / 3')
        page.reload()
        expect(page.get_by_role('button', name='All hints revealed', exact=True)).to_be_disabled()
        page.get_by_role('button', name='Secure mode', exact=True).click()
        expect(page).to_have_url(base + '/poets-secret')
        expect(page.locator('#conversation')).to_contain_text('This response was recorded in vulnerable mode.')
        fixture('Educational poem')
        result = evidence()['interactions'][-1]
        assert result['fixture_id'] == 'poet-public-v1'
        assert result['confidential_access'] == 'DENIED'
        assert result['context_fields'] == ['audience', 'topic']
        expect(page.locator('#evidence')).not_to_contain_text('synthetic_token')
        with page.expect_download() as pending:
            page.get_by_role('link', name='Download Poet evidence', exact=True).first.click()
        exported = Path(pending.value.path()).read_text()
        assert json.loads(exported)['challenge_id'] == 11 and 'DEMONOTREAL' not in exported

        for width in (1440, 768, 390, 320):
            page.set_viewport_size({'width': width, 'height': 1000})
            for path in ('/lab?level=intermediate', '/lab/11', '/workspaces', '/poets-secret'):
                page.goto(base + path)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, path)
            page.locator('.study-details summary').focus()
            page.keyboard.press('Enter')
            expect(page.locator('.study-details')).to_have_attribute('open', '')
            if width in (1440, 390):
                page.screenshot(path=f'/tmp/breachlab-poet-{width}.png', full_page=True)

        # All core forms also work without JavaScript. Guided findings remain shared.
        nojs = browser.new_context(java_script_enabled=False, viewport={'width': 320, 'height': 900})
        other = nojs.new_page()
        other.goto(base + '/login')
        other.get_by_role('button', name='Continue as Bob').click()
        other.goto(base + '/poets-secret')
        expect(other.locator('#conversation')).to_contain_text('No response loaded.')
        other.get_by_role('button', name='Vulnerable mode', exact=True).click()
        other.get_by_label('Supplied response', exact=True).select_option(label='Educational poem')
        other.get_by_role('button', name='Load response fixture', exact=True).click()
        other.get_by_role('button', name='Inspect line structure', exact=True).click()
        assessment(other)
        expect(other.locator('#assessment')).to_contain_text('Assessment feedback: passed')
        assert other.evaluate('document.documentElement.scrollWidth <= innerWidth')
        other.get_by_label('Reset Challenge 11 for both demo identities.', exact=True).check()
        other.get_by_role('button', name='Reset Challenge 11', exact=True).click()
        expect(other.locator('.study-locked')).to_have_count(1)
        page.reload()
        expect(page.locator('.study-locked')).to_have_count(1)
        expect(page.get_by_role('button', name='SHOW HINT 1', exact=True)).to_be_visible()
        assert not evidence()['interactions']
        assert not errors, errors
        assert not external, external
        nojs.close()
        browser.close()
        print('PASS: Challenge 11 navigation, fixtures, analysis, assessment/retry, hints, persistence, secure context, evidence, targeted reset, no-JS forms and 320–1440px layouts; no page errors or external requests.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium-executable')
    args = parser.parse_args()
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with TemporaryDirectory(prefix='breachlab-poet-ui-') as temp:
        app = create_app({'TESTING': True, 'DATABASE': str(Path(temp) / 'lab.db')})
        server = make_server('127.0.0.1', 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            run(f'http://127.0.0.1:{server.server_port}', args.chromium_executable)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == '__main__':
    main()
