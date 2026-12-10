from urllib.parse import parse_qs


def application(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET')
    path = environ.get('PATH_INFO', '/')
    query = environ.get('QUERY_STRING', '')
    get_params = parse_qs(query, keep_blank_values=True)

    post_params = {}
    if method == 'POST':
        content_type = environ.get('CONTENT_TYPE', '')
        if 'application/x-www-form-urlencoded' not in content_type and content_type != '':
            body = b'Content-Type must be application/x-www-form-urlencoded\n'
            start_response('415 Unsupported Media Type', [
                ('Content-Type', 'text/plain; charset=utf-8'),
                ('Content-Length', str(len(body))),
            ])
            return [body]

        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
            body = environ['wsgi.input'].read(length).decode('utf-8')
            post_params = parse_qs(body, keep_blank_values=True)
        except (ValueError, KeyError):
            post_params = {}

    lines = [f'Method: {method}', f'Path: {path}', '', 'GET parameters:']
    if get_params:
        lines += [f'  {key} = {value}' for key, value in get_params.items()]
    else:
        lines.append('  (empty)')

    lines.append('POST parameters:')
    if post_params:
        lines += [f'  {key} = {value}' for key, value in post_params.items()]
    else:
        lines.append('  (empty)')

    body_bytes = '\n'.join(lines).encode('utf-8')
    start_response('200 OK', [
        ('Content-Type', 'text/plain; charset=utf-8'),
        ('Content-Length', str(len(body_bytes))),
    ])
    return [body_bytes]
