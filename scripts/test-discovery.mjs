// Exercise the inline listener shipped to GitHub Pages without sending analytics.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

function openPage(referrer = '', search = '', path = '/blog/lecture-to-anki-flashcards.html') {
  const html = readFileSync('docs' + path, 'utf8');
  const script = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)]
    .find(([,src]) => src.includes('chrome_web_store_click'));
  assert.ok(script);
  const href = html.match(/<link rel="canonical" href="([^"]+)"/)?.[1];
  let click;
  const context = {
    URL, URLSearchParams, location: { search },
    document: {
      referrer, documentElement: { lang: 'en' },
      querySelector: () => href ? {href} : null,
      addEventListener(event, listener) { if (event === 'click') click = listener; }
    }
  };
  context.window = context;
  runInNewContext(script[1], context, { timeout: 1000 });
  return {
    events: () => context.dataLayer.filter(x => x[0] === 'event'),
    click(link) { click({ target: { closest: () => link } }); }
  };
}

test('AI referrals match exact host labels and omit query strings from event parameters', () => {
  for (const [ref, search, label] of [
    ['https://www.perplexity.ai/search/private', '', 'perplexity'],
    ['', '?utm_source=chatgpt.com&private=123', 'chatgpt'],
    ['https://gemini.google.com/app/private', '', 'gemini'],
  ]) {
    const events = openPage(ref, search).events();
    assert.equal(events.length, 1);
    assert.equal(events[0][1], 'ai_referral_view');
    assert.equal(events[0][2].ai_platform, label);
    assert.ok(!JSON.stringify(events).includes('private'));
  }
  for (const ref of ['https://chatgpt.com.example.org/', 'https://google.com/', 'https://audicap.work/']) {
    assert.equal(openPage(ref).events().length, 0);
  }
  assert.equal(openPage('https://chatgpt.com/', '', '/share.html').events().length, 0);
});

test('sample and store clicks are distinct and retain page and placement', () => {
  const page = openPage();
  const link = { href: 'https://audicap.work/samples/study-skills-anki.csv', closest: () => null, dataset: {sample:'anki_csv'} };
  page.click(link);
  page.click({href:'https://chromewebstore.google.com/detail/audicap/id?utm_campaign=anki', closest: s => s === 'header', textContent: 'Install'});
  const events = page.events();
  assert.deepEqual(Array.from(events, e => e[1]), ['guide_sample_click', 'chrome_web_store_click']);
  assert.equal(events[0][2].sample_type, 'anki_csv');
  assert.equal(events[1][2].campaign, 'anki');
  assert.equal(events[1][2].cta_location, 'header');
  assert.equal(events[1][2].content_path, '/blog/lecture-to-anki-flashcards.html');
});
