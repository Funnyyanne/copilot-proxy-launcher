"""Interactive Microsoft 365 Copilot Chat. No local token or prompt cache."""
import json
import os
import re
import sys
import time
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

GRAPH = 'https://graph.microsoft.com/beta/copilot/conversations'
SCOPES = 'Sites.Read.All Mail.Read People.Read.All OnlineMeetingTranscript.Read.All Chat.Read ChannelMessage.Read.All ExternalItem.Read.All'
GUID = r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'


proxy = ''


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def post(url, data, token=None):
    if token:
        headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
        body = json.dumps(data).encode()
    else:
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        body = urlencode(data).encode()
    request = Request(url, body, headers)
    if proxy:
        request.set_proxy(proxy[7:], 'http')
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=90) as response:
            return json.load(response)
    except HTTPError as exc:
        if url.endswith('/token') and exc.code == 400:
            error = json.load(exc).get('error')
            if error in ('authorization_pending', 'slow_down'):
                return {'error': error}
        hint = {401: '授权无效或已过期', 403: '检查组织策略、应用权限和许可证',
                407: '代理要求身份验证', 429: '稍后重试'}.get(exc.code, '检查应用注册和授权')
        raise RuntimeError(f'{url.split("/")[2]} HTTP {exc.code}，{hint}') from None

    except URLError as exc:
        match = re.search(r'Tunnel connection failed: (\d{3})', str(exc.reason))
        if proxy and match:
            raise RuntimeError(f'代理拒绝连接 {url.split("/")[2]}，CONNECT HTTP {match[1]}') from None
        raise RuntimeError(f'无法连接 {url.split("/")[2]}，请检查代理、TLS 和网络') from None


def login(client):
    base = 'https://login.microsoftonline.com/organizations/oauth2/v2.0/'
    tenant = os.getenv('COPILOT_TENANT_ID')
    if tenant:
        if not re.fullmatch(GUID, tenant):
            raise RuntimeError('COPILOT_TENANT_ID 必须是租户 GUID')
        base = base.replace('organizations', tenant)
    device = post(base + 'devicecode', {'client_id': client, 'scope': SCOPES})
    print('请在微软页面核对应用和权限，仅输入本次生成的设备码。不要分享此码。')
    print(device['verification_uri'], device['user_code'], flush=True)
    delay = max(1, int(device.get('interval', 5)))
    deadline = time.monotonic() + int(device['expires_in'])
    while time.monotonic() + delay < deadline:
        time.sleep(delay)
        result = post(base + 'token', {'client_id': client, 'device_code': device['device_code'],
                      'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})
        if result.get('access_token'):
            return result['access_token']
        if result.get('error') == 'slow_down':
            delay += 5
    raise RuntimeError('设备码已过期，请重新运行')


def chat(token):
    conversation = None
    print('已获得授权。输入问题，/new 新建对话，/exit 退出。')
    while True:
        question = input('你> ').strip()
        if question == '/exit':
            return
        if question == '/new':
            conversation = None
            continue
        if not question:
            continue
        if not conversation:
            conversation = post(GRAPH, {}, token)['id']
            if not conversation:
                raise RuntimeError('未返回对话 ID')
        reply = post(GRAPH + '/' + quote(conversation, safe='') + '/chat',
                     {'message': {'text': question},
                      'locationHint': {'timeZone': os.getenv('COPILOT_TIMEZONE', 'Asia/Shanghai')}}, token)
        messages = reply.get('messages') or []
        if not messages or not messages[-1].get('text') or (len(messages) == 1 and messages[0]['text'] == question):
            raise RuntimeError('未收到可显示的回答')
        print('Copilot>', re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]', '', messages[-1]['text']))


if __name__ == '__main__':
    proxy = sys.argv[1] if len(sys.argv) > 1 else ''
    try:
        client = os.getenv('COPILOT_CLIENT_ID', '')
        if not re.fullmatch(GUID, client):
            raise RuntimeError('请先设置组织批准的应用 ID（COPILOT_CLIENT_ID），无需密码或密钥')
        chat(login(client))
    except (EOFError, KeyboardInterrupt):
        print()
    except RuntimeError as exc:
        sys.exit(str(exc))
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
        sys.exit('无法完成请求，请检查代理、TLS、网络连接和微软 API 响应。')
