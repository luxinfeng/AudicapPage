import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const html = readFileSync(new URL('../docs/checkout.html', import.meta.url), 'utf8');
const code = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].find(([, source]) => source.includes('PADDLE_INIT'))?.[1];
assert.ok(code, 'Missing compiled checkout script');

function simulate(mode, origin = 'https://audicap.work', environment = 'production') {
  const requests = [];
  const window = { location: { origin, search: '?txn=sample_txn&env=' + environment +
    (mode === 'config' ? '' : '&token=sample_token') } };
  let emit;
  const Paddle = {
    Environment: { set() {} },
    Initialize({ eventCallback }) {
      if (mode === 'init') throw new Error('private diagnostic');
      emit = eventCallback;
    },
    Checkout: { open() {} },
  };
  if (mode !== 'load') window.Paddle = Paddle;
  runInNewContext(code, {
    window, Paddle, URLSearchParams, document: { getElementById: () => ({ style: {} }) },
    fetch: async (url, options) => { requests.push({ url, options }); },
  });
  if (emit) {
    emit({ name: 'checkout.' + mode });
    if (mode === 'error') emit({ name: 'checkout.error' });
  }
  for (const { url, options } of requests) {
    assert.equal(url, 'https://api.audicap.work/v1/error-report');
    assert.equal(options.referrerPolicy, 'no-referrer');
    assert.equal(options.credentials, 'omit');
    assert.doesNotMatch(options.body, /sample_txn|sample_token|private diagnostic/);
  }
  return requests.map(({options}) => JSON.parse(options.body).context);
}

for (const mode of ['load', 'config', 'init', 'error']) {
  assert.deepEqual(simulate(mode), ['PADDLE_' + mode.toUpperCase()]);
}
for (const mode of ['closed', 'completed']) assert.deepEqual(simulate(mode), []);
assert.deepEqual(simulate('error', 'https://audicap.work', 'sandbox'), []);
assert.deepEqual(simulate('error', 'http://localhost:4321'), []);
console.log('8 checkout scenarios passed with a simulated browser and no network');
