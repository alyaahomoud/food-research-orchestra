"""Single-account private web gateway. Deploy only behind managed HTTPS."""
import base64, binascii, hmac, os
from pathlib import Path

HTML = Path(__file__).with_name('index.html').read_bytes()
USER = os.environ.get('ORCHESTRA_USER', '')
PASSWORD = os.environ.get('ORCHESTRA_PASSWORD', '')
READY = bool(USER and ':' not in USER and len(PASSWORD) >= 12 and PASSWORD.isascii() and USER.isascii())
print('Authentication configuration: user_present=%s user_valid=%s password_present=%s password_length_valid=%s password_ascii=%s' % (bool(USER), bool(USER and ':' not in USER and USER.isascii()), bool(PASSWORD), len(PASSWORD) >= 12, PASSWORD.isascii()), flush=True)
SECURITY = [('Cache-Control','no-store, private'), ('X-Content-Type-Options','nosniff'), ('X-Frame-Options','DENY'), ('Referrer-Policy','no-referrer'), ('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'"), ('Permissions-Policy','camera=(), microphone=(), geolocation=()'), ('X-Robots-Tag','noindex, nofollow, noarchive'), ('Vary','Authorization')]

def authorized(header):
    try:
        scheme, encoded = header.split(' ',1)
        if scheme.lower() != 'basic' or len(encoded)>8192: return False
        actual = base64.b64decode(encoded, validate=True)
        return hmac.compare_digest(actual, (USER+':'+PASSWORD).encode('ascii'))
    except (ValueError, UnicodeError, binascii.Error):
        return False

def app(environ, start_response):
    method, path = environ.get('REQUEST_METHOD','GET'), environ.get('PATH_INFO','/')
    def respond(status, body, content_type='text/plain; charset=utf-8', extra=()):
        start_response(status, SECURITY+[('Content-Type',content_type),('Content-Length',str(len(body)))]+list(extra))
        return [b'' if method=='HEAD' else body]
    if method not in ('GET','HEAD'):
        return respond('405 Method Not Allowed',b'Method not allowed',extra=[('Allow','GET, HEAD')])
    if path == '/healthz':
        return respond('200 OK' if READY else '503 Service Unavailable',b'ok' if READY else b'not ready')
    if not READY:
        return respond('503 Service Unavailable',b'Private service is not configured.')
    if not authorized(environ.get('HTTP_AUTHORIZATION','')):
        return respond('401 Unauthorized',b'Authentication required.',extra=[('WWW-Authenticate','Basic realm="Food Research Orchestra", charset="UTF-8"')])
    if path in ('/','/index.html'):
        return respond('200 OK',HTML,'text/html; charset=utf-8')
    return respond('404 Not Found',b'Not found')
