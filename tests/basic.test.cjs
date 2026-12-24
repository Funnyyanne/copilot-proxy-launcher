const {test} = require('node:test');
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const {ask, checkPage, clean} = require('../basic.cjs');

test('only supported HTTPS chat origins', () => {
  for (const url of ['https://login.microsoftonline.com/', 'https://copilot.cloud.microsoft.example/', 'http://copilot.cloud.microsoft/', 'https://m365.cloud.microsoft/mail'])
    assert.throws(() => checkPage({url: () => url}));
  assert.equal(clean('a\x1b]0;test\x07'), 'a]0;test');
});

test('Edge with intercepted local fixture', {timeout: 40000}, async t => {
  const browser = await chromium.launch({channel:'msedge', headless:true});
  t.after(() => browser.close());
  const page = await browser.newPage();
  page.setDefaultTimeout(4000);
  await page.route('**/*', route => route.fulfill({contentType:'text/html', body:`
    <meta charset="utf-8"><textarea></textarea><button hidden>Stop generating</button>
    <script>
      const box = document.querySelector('textarea'), stop = document.querySelector('button');
      box.onkeydown = e => {
        if (e.key !== 'Enter') return;
        e.preventDefault();
        const q = box.value;
        box.value = '';
        if (q === '无回答') return;
        const a = document.createElement('div');
        a.dataset.content = 'ai-message';
        a.textContent = '等待';
        document.body.append(a);
        stop.hidden = false;
        setTimeout(() => { a.textContent = '回答：' + q; stop.hidden = true; }, 400);
      };
    </script>`}));
  await page.goto('https://copilot.cloud.microsoft/');
  for (const text of ['你好', '继续']) assert.equal(await ask(page, text, 9000), '回答：' + text);
  await assert.rejects(ask(page, '无回答', 500), /未确认/);
  await page.fill('textarea','草稿');
  await assert.rejects(ask(page, '不要覆盖'), /草稿/);
  assert.equal(await page.inputValue('textarea'), '草稿');
  await page.evaluate(() => document.body.append(document.createElement('textarea')));
  await assert.rejects(ask(page, '不要发送'), /唯一/);
});
