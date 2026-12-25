# Final evaluation questions

20 questions with their expected evidence and a reference answer. "or" means either piece of code is enough.

## F01 (exact)

**Question:** What does HTTPAdapter.proxy_headers return?

**Expected evidence:** `` src/requests/adapters.py::HTTPAdapter.proxy_headers ``

**Reference answer:** A dict of headers to send to the proxy. If the proxy URL contains a username, it holds a Proxy-Authorization header with the Basic auth value. Otherwise it is empty.

## F02 (exact)

**Question:** Explain guess_json_utf

**Expected evidence:** `` src/requests/utils.py::guess_json_utf ``

**Reference answer:** It guesses which UTF encoding JSON bytes use from the first four bytes. It checks for a byte order mark first, then uses the number and position of null bytes to choose UTF-8, UTF-16 or UTF-32 (big or little endian). It returns None if nothing fits.

## F03 (exact)

**Question:** How is RequestsCookieJar.set_cookie implemented?

**Expected evidence:** `` src/requests/cookies.py::RequestsCookieJar.set_cookie ``

**Reference answer:** If the cookie value starts and ends with a double quote, it removes the escaped quotes (\") from the value. It then calls the parent CookieJar's set_cookie.

## F04 (natural language)

**Question:** How are percent-escapes in a URL cleaned up so the URL is quoted consistently?

**Expected evidence:** `` src/requests/utils.py::requote_uri ``; `` src/requests/utils.py::unquote_unreserved ``

**Reference answer:** requote_uri first calls unquote_unreserved, which decodes only the escapes that stand for unreserved characters, and then quotes any illegal characters. If an escape is invalid (InvalidURL), it quotes the original URI instead, which also escapes the stray percent signs.

## F05 (natural language)

**Question:** How does Requests handle a file path that points inside a zip archive?

**Expected evidence:** `` src/requests/utils.py::extract_zipped_paths ``

**Reference answer:** extract_zipped_paths returns a path that exists unchanged. Otherwise it walks up the path to find the archive, extracts the member to a temporary file and returns that file's path. If there is no valid archive or member, it returns the original path.

## F06 (natural language)

**Question:** How are the Link headers of a response parsed and made available?

**Expected evidence:** `` src/requests/models.py::Response.links ``; `` src/requests/utils.py::parse_header_links ``

**Reference answer:** The Response.links property reads the link header and passes it to parse_header_links, which returns a list of dicts holding the url and its parameters. links then returns a dict keyed by each link's rel, or by its url when there is no rel.

## F07 (natural language)

**Question:** Where does the library measure how long a request took?

**Expected evidence:** `` src/requests/sessions.py::Session.send ``

**Reference answer:** In Session.send. It reads preferred_clock just before and after adapter.send and stores the difference as a timedelta in r.elapsed.

## F08 (vague)

**Question:** Why does an error response count as false in an if statement?

**Expected evidence:** `` src/requests/models.py::Response.__bool__ ``

**Reference answer:** Response.__bool__ returns self.ok, which is False when raise_for_status raises an HTTPError, meaning a 4xx or 5xx status.

## F09 (vague)

**Question:** What goes wrong if I leave the http:// off an address?

**Expected evidence:** `` src/requests/models.py::PreparedRequest.prepare_url ``

**Reference answer:** prepare_url finds no scheme and raises MissingSchema, with a message suggesting https:// in front of the address. An address containing a colon that doesn't start with http, such as localhost:8000, skips this check and is left as it is.

## F10 (vague)

**Question:** What gets cleaned up when I close a session?

**Expected evidence:** `` src/requests/sessions.py::Session.close ``; `` src/requests/adapters.py::HTTPAdapter.close ``

**Reference answer:** Session.close calls close on every mounted adapter. HTTPAdapter.close clears its pool manager and every proxy manager, which closes the pooled connections.

## F11 (multi hop)

**Question:** How are query parameters set on a session and on a request combined and added to the URL?

**Expected evidence:** `` src/requests/sessions.py::Session.prepare_request ``; `` src/requests/sessions.py::merge_setting ``; `` src/requests/models.py::PreparedRequest.prepare_url ``; `` src/requests/models.py~~urlencode(result, doseq=True) ``

**Reference answer:** Session.prepare_request calls merge_setting on the two sets of params. Request values override session values, and keys set to None are dropped. PreparedRequest.prepare_url encodes the result with _encode_params and appends it to any query already in the URL.

## F12 (multi hop)

**Question:** How are hooks set on a session combined with a request's own hooks and attached to the prepared request?

**Expected evidence:** `` src/requests/sessions.py::Session.prepare_request ``; `` src/requests/sessions.py::merge_hooks ``; `` src/requests/sessions.py::merge_setting ``; `` src/requests/models.py::PreparedRequest.prepare_hooks ``; `` src/requests/models.py::RequestHooksMixin.register_hook ``

**Reference answer:** Session.prepare_request calls merge_hooks. If either side has no response hooks, the other side is used; otherwise merge_setting merges them, so the request's response hooks replace the session's. PreparedRequest.prepare_hooks then calls register_hook for each event, which checks the event name and adds the callable hooks.

## F13 (multi hop)

**Question:** With allow_redirects=False, how does the response still know what the next request would be?

**Expected evidence:** `` src/requests/sessions.py::Session.send ``; `` src/requests/sessions.py::SessionRedirectMixin.resolve_redirects ``; `` src/requests/models.py::Response.next ``

**Reference answer:** Session.send runs resolve_redirects with yield_requests=True and takes the first item. In that mode resolve_redirects yields the prepared next request instead of sending it. Session.send stores it in r._next, and the Response.next property returns it.

## F14 (multi hop)

**Question:** How do a username and password written inside a URL become an Authorization header?

**Expected evidence:** `` src/requests/models.py::PreparedRequest.prepare_auth ``; `` src/requests/utils.py::get_auth_from_url ``; `` src/requests/auth.py::HTTPBasicAuth.__call__ ``; `` src/requests/auth.py::_basic_auth_str ``

**Reference answer:** When no auth is given, prepare_auth calls get_auth_from_url, which returns the unquoted username and password. prepare_auth wraps them in HTTPBasicAuth, whose __call__ sets the Authorization header to the value from _basic_auth_str: 'Basic ' plus the base64 of username:password.

## F15 (docs config)

**Question:** How do the docs suggest setting up automatic retries for failed connections?

**Expected evidence:** `` docs/user/advanced.rst~~HTTPAdapter(max_retries=retries) ``

**Reference answer:** Create a urllib3 Retry object (for example with total, backoff_factor, status_forcelist and allowed_methods) and mount HTTPAdapter(max_retries=retries) on a Session. Requests does not retry failed connections by default.

## F16 (docs config)

**Question:** According to the documentation, how do I stop Requests from using my netrc file?

**Expected evidence:** `` docs/user/authentication.rst~~setting `trust_env` to `False` ``

**Reference answer:** Set trust_env to False on a Session: s = requests.Session(); s.trust_env = False.

## F17 (docs config)

**Question:** Which options does the project's pytest configuration set?

**Expected evidence:** `` pyproject.toml~~--doctest-modules ``

**Reference answer:** In [tool.pytest.ini_options] of pyproject.toml: addopts is --doctest-modules, doctest_optionflags is NORMALIZE_WHITESPACE ELLIPSIS, minversion is 6.2 and testpaths is tests.

## F18 (unanswerable)

**Question:** How does Requests slow down outgoing calls to stay under a rate limit?

**Expected evidence:** none, the right verdict is "not enough"

**Reference answer:** It doesn't. The repository has no rate limiter. The docs only show rate-limit headers returned by GitHub.

## F19 (unanswerable)

**Question:** Where does Requests resume a partly finished download from where it stopped?

**Expected evidence:** none, the right verdict is "not enough"

**Reference answer:** It doesn't. No code resumes downloads. status_codes.py only has a status name called resume.

## F20 (unanswerable)

**Question:** How long does Requests keep DNS lookups in its cache?

**Expected evidence:** none, the right verdict is "not enough"

**Reference answer:** It has no DNS cache. The repository only mentions DNS in passing, for example in comments, proxy docs and the changelog.