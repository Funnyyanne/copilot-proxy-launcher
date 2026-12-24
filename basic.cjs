'use strict';
const {createInterface} = require('node:readline/promises');
const {setTimeout: wait} = require('node:timers/promises');
class ChatError extends Error {}
const home = 'https://copilot.cloud.microsoft/';
const clean = text => text.replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g, '');

function checkPage(page) {
  const url = new URL(page.url());
  if (url.origin !== new URL(home).origin &&
      !(url.origin === 'https://m365.cloud.microsoft' && /^\/chat(?:\/|$)/.test(url.pathname))) {
    throw new ChatError('请在 Edge 完成登录并返回微软 Copilot 聊天页面。');
  }
}

async function editor(page) {
  checkPage(page);
  const box = page.locator('textarea:visible, [contenteditable=true]:visible').filter({
    hasNot: page.locator('[contenteditable=true]')
  });
  if (await box.count() !== 1 || !await box.isEditable())
    throw new ChatError('无法唯一识别输入框，请打开空白聊天并关闭其他编辑框。');
  return box;
}

async function ask(page, text, timeout = 120000) {
  const box = await editor(page);
  const replies = page.locator([
    '[data-content="ai-message"]:visible', '[data-message-author-role="assistant"]:visible',
    '[data-testid="ai-message"]:visible', '[data-testid="assistant-message"]:visible',
    '[data-testid="markdown-reply"]:visible', '[data-testid="copilot-response"]:visible', '[data-testid="answer-text"]:visible'
  ].join(','));
  const before = await replies.count();
  const field = await box.elementHandle();
  if (await field.evaluate(el => (el.value ?? el.innerText).trim())) throw new ChatError('请先处理草稿。');
  checkPage(page);
  await field.fill(text);
  checkPage(page);
  await field.press('Enter');
  const stop = page.getByRole('button', {name: /stop (generating|responding)|停止(响应|生成|回答|回應)/i});
  const end = Date.now() + timeout;
  let last = '', since = 0;
  while (Date.now() < end) {
    checkPage(page);
    if (await replies.count() > before) {
      const answer = (await replies.last().innerText()).trim();
      if (answer !== last || await stop.first().isVisible()) {
        last = answer;
        since = Date.now();
      } else if (answer && Date.now() - since >= 2500) {
        return clean(answer);
      }
    }
    await wait(350);
  }
  throw new ChatError('未确认完整回答。请检查网页，不要重复发送。选中答复后可用 /read。');
}

async function main() {
  let chromium;
  try { ({chromium} = require('playwright-core')); }
  catch { throw new ChatError('请在仓库目录运行 npm install --ignore-scripts'); }
  const proxy = process.argv[2];
  if (proxy && (Number(proxy.split(':').pop()) > 65535 || !/^http:\/\/[a-zA-Z0-9][a-zA-Z0-9.-]*:[1-9]\d{0,4}$/.test(proxy)))
    throw new ChatError('代理格式应为 http://HOST:PORT');
  const browser = await chromium.launch({channel:'msedge', headless:false,
    ...(proxy ? {proxy:{server:proxy}} : {})});
  const rl = createInterface({input:process.stdin, output:process.stdout});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    const response = await page.goto(home, {waitUntil:'commit', timeout:60000});
    if (response && !response.ok()) throw new ChatError('网页访问失败 HTTP ' + response.status());
    console.log('在 Edge 登录并打开聊天，保持窗口开启。/ready 检查输入框，/read 读取选中文字，/exit 退出。');
    while (browser.isConnected() && !page.isClosed()) {
      const text = (await rl.question('你> ')).trim();
      if (text === '/exit') break;
      if (!text) continue;
      try {
        if (text === '/ready') {
          await editor(page);
          console.log('检测到可编辑输入框，尚未验证问答。');
        } else if (text === '/read') {
          checkPage(page);
          console.log(clean(await page.evaluate(() => window.getSelection().toString())) || '请先选中网页回答。');
        } else {
          console.log('Copilot>', await ask(page, text));
        }
      } catch (error) {
        console.error(error instanceof ChatError ?
          error.message.split('\n')[0] : '页面操作失败，请检查网页，脚本不会自动重发。');
      }
    }
  } finally {
    rl.close();
    await browser.close();
  }
}

module.exports = {ask, checkPage, clean};
if (require.main === module) main().catch(error => {
  console.error(/^(请在仓库|代理格式|网页访问失败)/.test(error.message) ? error.message :
    '无法启动或连接 Edge，请检查安装、组织策略、代理及网络。');
  process.exitCode = 1;
});
