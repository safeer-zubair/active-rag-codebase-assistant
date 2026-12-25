# Graded review: final run

Graded by Claude, which also wrote the questions and the answer key. This is not an independent human review.

"Yes" means the answer covers the question and has no false statement that matters. "Partly" means a needed step is missing or vague, or one statement is false.

| Result | Runs |
|---|---|
| Correct answer | 27 |
| Partly correct answer | 3 (F04 repeat 1, F12 repeat 1, F14 repeat 2) |
| Wrong answer | 0 |
| No answer to an answerable question | 4 (F09 twice, F11 repeat 2, F14 repeat 1) |
| Correctly not answered | 6 (F18, F19 and F20, twice each) |

## Original score and the F13 correction

The F13 answer key was too strict, because it also required Response.next. The original score stands as the official one. The second column shows the effect of removing that requirement.

| Measure | Original | With F13 corrected |
|---|---|---|
| Active loop recall | 90.8% | 92.8% |
| Right "enough" | 26 | 28 |
| Wrong "enough" | 4 | 2 |
| Right "not enough" | 8 | 8 |
| Wrong "not enough" | 2 | 2 |

## F01 (repeat 1)

**Question:** What does HTTPAdapter.proxy_headers return?

**Expected evidence:** src/requests/adapters.py::HTTPAdapter.proxy_headers

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the provided source code, `HTTPAdapter.proxy_headers` returns a dictionary containing headers to be added to any request sent through a proxy [src/requests/adapters.py:613-632]. 

Specifically, the method works as follows:
1. It initializes an empty dictionary `headers` of type `dict[str, str]` [src/requests/adapters.py:613-632].
2. It extracts the username and password from the given `proxy` URL using `get_auth_from_url(proxy)` [src/requests/adapters.py:613-632].
3. If a username is present, it computes a basic authentication string via `_basic_auth_str(username, password)` and assigns it to `headers["Proxy-Authorization"]` [src/requests/adapters.py:613-632].
4. Finally, it returns the `headers` dictionary [src/requests/adapters.py:613-632].

This implementation is located in `src/requests/adapters.py` within the `HTTPAdapter.proxy_headers` method (lines 613–632) [src/requests/adapters.py:613-632].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F02 (repeat 1)

**Question:** Explain guess_json_utf

**Expected evidence:** src/requests/utils.py::guess_json_utf

**Verdict:** true_sufficient | **Recall:** 1.0

The `guess_json_utf` function is located in `src/requests/utils.py` [src/requests/utils.py:1008-1037]. Its purpose is to determine the UTF encoding of a given `bytes` object containing JSON data by inspecting the first four bytes of the sample [src/requests/utils.py:1008-1037].

Here is how the implementation works:
1. It takes a byte sequence (`data`) and extracts a sample of the first four bytes: `sample = data[:4]` [src/requests/utils.py:1008-1037].
2. It checks for Byte Order Marks (BOM) at the beginning of the sample [src/requests/utils.py:1008-1037]:
   - If the sample matches `codecs.BOM_UTF32_LE` or `codecs.BOM_UTF32_BE`, it returns `"utf-32"` [src/requests/utils.py:1008-1037].
   - If the first three bytes match `codecs.BOM_UTF8`, it returns `"utf-8-sig"` [src/requests/utils.py:1008-1037].
   - If the first two bytes match `codecs.BOM_UTF16_LE` or `codecs.BOM_UTF16_BE`, it returns `"utf-16"` [src/requests/utils.py:1008-1037].
3. If no BOM is present, it counts the occurrences of null bytes (`_null`) within the sample (`nullcount = sample.count(_null)`) [src/requests/utils.py:1008-1037]:
   - If `nullcount` is `0`, it returns `"utf-8"` [src/requests/utils.py:1008-1037].
   - If `nullcount` is `2`, it checks positions to differentiate between big-endian and little-endian UTF-16: if the 1st and 3rd bytes are null (`sample[::2] == _null2`), it returns `"utf-16-be"` [src/requests/utils.py:1008-1037]; if the 2nd and 4th bytes are null (`sample[1::2] == _null2`), it returns `"utf-16-le"` [src/requests/utils.py:1008-1037].
   - If `nullcount` is `3`, it checks positions to differentiate between big-endian and little-endian UTF-32: if the first three bytes are null (`sample[:3] == _null3`), it returns `"utf-32-be"` [src/requests/utils.py:1008-1037]; if the last three bytes are null (`sample[1:] == _null3`), it returns `"utf-32-le"` [src/requests/utils.py:1008-1037].
4. If the encoding cannot be determined through these checks, it returns `None` [src/requests/utils.py:1008-1037].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F03 (repeat 1)

**Question:** How is RequestsCookieJar.set_cookie implemented?

**Expected evidence:** src/requests/cookies.py::RequestsCookieJar.set_cookie

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the supplied evidence, `RequestsCookieJar.set_cookie` is implemented in `src/requests/cookies.py` on lines 382 to 389 [src/requests/cookies.py:382-389]. 

The method works as follows:
1. It accepts a `cookie` of type `Cookie`, along with optional positional (`*args`) and keyword (`**kwargs`) arguments [src/requests/cookies.py:382-389].
2. It checks whether the cookie's value is not `None` and is enclosed in double quotes (starting and ending with `"`) [src/requests/cookies.py:382-389].
3. If it is quoted in this manner, it strips the escaped quotes by replacing `\\"` with an empty string (`""`) on the cookie's value [src/requests/cookies.py:382-389].
4. Finally, it calls and returns the `set_cookie` method of the superclass (`super().set_cookie(cookie, *args, **kwargs)`) [src/requests/cookies.py:382-389].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F04 (repeat 1)

**Question:** How are percent-escapes in a URL cleaned up so the URL is quoted consistently?

**Expected evidence:** src/requests/utils.py::requote_uri; src/requests/utils.py::unquote_unreserved

**Verdict:** true_sufficient | **Recall:** 1.0

Percent-escapes in a URL are cleaned up and quoted consistently through an unquote/quote cycle implemented in the `requote_uri` function located in `src/requests/utils.py` [src/requests/utils.py:704-723]. 

Here is how the process works based on the source code:

1. **Unquoting Unreserved Characters:**
   `requote_uri` first calls `unquote_unreserved(uri)` to un-escape any percent-escape sequences in the URI that correspond to unreserved characters, while leaving reserved, illegal, and non-ASCII bytes encoded [src/requests/utils.py:704-723][src/requests/utils.py:680-701]. 
   - The `unquote_unreserved` function splits the URI by `%` [src/requests/utils.py:680-701].
   - For each part following a `%`, it checks if the following two characters (`h`) are alphanumeric and represent a valid two-character hex value [src/requests/utils.py:680-701]. 
   - If valid, it converts the hex value to its character representation (`c`) [src/requests/utils.py:680-701]. If `c` is in `UNRESERVED_SET`, it replaces the percent-escape with the actual character; otherwise, it leaves the percent-escape intact [src/requests/utils.py:680-701]. If the sequence is invalid or not alphanumeric, it also leaves the percent-escape as-is [src/requests/utils.py:680-701].

2. **Re-quoting the URI:**
   After unquoting the unreserved characters, `requote_uri` passes the result to `quote()` using a specific set of safe characters (`!#$%&'()*+,/:;=?@[]~`), ensuring that illegal characters are properly quoted without modifying reserved, unreserved, or `%` characters [src/requests/utils.py:704-723].

3. **Handling Invalid URLs:**
   If `unquote_unreserved(uri)` raises an `InvalidURL` exception (due to a malformed percent-escape sequence), `requote_uri` catches the exception and falls back to quoting the original URI using a slightly different safe set (`!#$&'()*+,/:;=?@[]~`) to ensure any unquoted percent signs (such as those found in certain redirects) are properly encoded without causing issues [src/requests/utils.py:704-723][tests/test_utils.py:476-493].

- Correct (yes / partly / no): **partly**
- Every claim supported by its citation: No. One sentence is false.
- Notes: The overall explanation is right, but it says an invalid escape is left as it is. In fact unquote_unreserved raises InvalidURL when the two characters are alphanumeric but not valid hex. The answer's own point 3 says this correctly, so it contradicts itself.

## F05 (repeat 1)

**Question:** How does Requests handle a file path that points inside a zip archive?

**Expected evidence:** src/requests/utils.py::extract_zipped_paths

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the supplied evidence, Requests handles file paths pointing inside a zip archive using the `extract_zipped_paths` function located in `src/requests/utils.py` [src/requests/utils.py:290-325]. 

Here is how the implementation works step-by-step:

1. **Path Validation Check**: First, the function checks whether the provided path already exists using `os.path.exists(path)`. If it is a valid, existing path, it is returned immediately without modification [src/requests/utils.py:290-325].
2. **Splitting Archive and Member**: If the path does not exist, the function splits the path using `os.path.split(path)` to separate what could be a zip archive from a member file inside that archive [src/requests/utils.py:290-325]. It loops upward, splitting path components until it finds a valid path that exists on the filesystem, accumulating the remaining parts as the member name [src/requests/utils.py:290-325].
3. **Zip Verification**: It checks whether the identified archive path is a valid zip file using `zipfile.is_zipfile(archive)`. If it is not a valid zip file, the original path is returned [src/requests/utils.py:290-325].
4. **Member Verification**: It opens the zip archive via `zipfile.ZipFile(archive)` and checks if the member exists in the archive using `member not in zip_file.namelist()`. If the member is absent, the original path is returned [src/requests/utils.py:290-325].
5. **Extraction to Temporary File**: If both the zip archive and the member are valid, the file content is extracted [src/requests/utils.py:290-325]:
   - A suffix is determined from the member file extension using `os.path.splitext(member.split("/")[-1])[-1]` [src/requests/utils.py:290-325].
   - A temporary file is created using `tempfile.mkstemp(suffix=suffix)` [src/requests/utils.py:290-325].
   - The contents of the zipped member are read via `zipfile.read(member)` and written to the temporary file descriptor using `os.write(fd)` [src/requests/utils.py:290-325].
   - Finally, the file descriptor is closed, and the function returns the new `extracted_path` to the temporary file [src/requests/utils.py:290-325].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F06 (repeat 1)

**Question:** How are the Link headers of a response parsed and made available?

**Expected evidence:** src/requests/models.py::Response.links; src/requests/utils.py::parse_header_links

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the supplied evidence, the Link headers of a response are parsed and made available through the `Response.links` property and the `parse_header_links` utility function. Here is how they work:

1. **Retrieval and Property Access (`Response.links`)**:
   - The `Response.links` property (located in `src/requests/models.py`) checks the response headers for a `"link"` header using `self.headers.get("link")` [src/requests/models.py:1126-1142].
   - If the header exists, its value is passed to `parse_header_links(header)` [src/requests/models.py:1126-1142].
   - It iterates through the resulting parsed links, using the `rel` attribute or `url` as the dictionary key (`resolved_links[key] = link`), and returns a dictionary of the resolved links [src/requests/models.py:1126-1142].

2. **Parsing Logic (`parse_header_links`)**:
   - Located in `src/requests/utils.py`, `parse_header_links` takes a string value of Link headers [src/requests/utils.py:965-999].
   - It strips leading and trailing characters (`' "`) and splits the string using `re.split(", *<", value)` to handle multiple links [src/requests/utils.py:965-999].
   - For each split segment, it separates the URL and parameters by splitting on `;` [src/requests/utils.py:965-999].
   - The URL is cleaned of wrapping characters (`<`, `>`, `'`, `"`) and stored under the `"url"` key in a dictionary [src/requests/utils.py:965-999].
   - It iterates through the remaining parameters, splitting each on `=` to extract key-value pairs, stripping unwanted characters (`' "`), and adding them to the link dictionary [src/requests/utils.py:965-999].
   - Finally, it appends each parsed link dictionary to a list and returns it [src/requests/utils.py:965-999].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F07 (repeat 1)

**Question:** Where does the library measure how long a request took?

**Expected evidence:** src/requests/sessions.py::Session.send

**Verdict:** true_sufficient | **Recall:** 1.0

The library measures how long a request took inside the `Session.send()` method located in `src/requests/sessions.py` [src/requests/sessions.py:752-829]. 

Specifically, the timing mechanism works as follows:
1. Before sending the request, the start time is recorded using `preferred_clock()` [src/requests/sessions.py:752-829]. The `preferred_clock` function uses `time.perf_counter` on Windows platforms and `time.time` on other platforms [src/requests/sessions.py:1-73].
2. The request is sent via `adapter.send(request, **kwargs)` [src/requests/sessions.py:752-829].
3. Immediately after `adapter.send()` finishes, the elapsed duration is calculated by subtracting the start time from the current `preferred_clock()` value [src/requests/sessions.py:752-829].
4. This elapsed duration is stored on the response object (`r.elapsed`) as a `timedelta` object (`timedelta(seconds=elapsed)`) [src/requests/sessions.py:752-829].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F08 (repeat 1)

**Question:** Why does an error response count as false in an if statement?

**Expected evidence:** src/requests/models.py::Response.__bool__

**Verdict:** true_sufficient | **Recall:** 1.0

An error response evaluates to `false` in an `if` statement because the `Response` class implements the `__bool__` method (along with an alias `__nonzero__`) [src/requests/models.py:837-845][src/requests/models.py:847-855]. 

Specifically:
- `Response.__bool__` returns the boolean value of the `ok` property [src/requests/models.py:837-845].
- The `ok` property (`Response.ok`) attempts to call `self.raise_for_status()` [src/requests/models.py:861-874]. If an `HTTPError` is raised (which happens when the status code falls into the 4xx client error or 5xx server error ranges) [src/requests/models.py:1144-1171], `ok` catches the exception and returns `False` [src/requests/models.py:861-874]. Otherwise, if the status code is less than 400 (between 200 and 400), it returns `True` [src/requests/models.py:837-845][src/requests/models.py:861-874].

This implementation is located in `src/requests/models.py` under `Response.__bool__`, `Response.__nonzero__`, and `Response.ok` [src/requests/models.py:837-845][src/requests/models.py:847-855][src/requests/models.py:861-874].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F09 (repeat 1)

**Question:** What goes wrong if I leave the http:// off an address?

**Expected evidence:** src/requests/models.py::PreparedRequest.prepare_url

**Verdict:** true_insufficient | **Recall:** 0.0

_No answer. _

- Correct (yes / partly / no): **no answer**
- Every claim supported by its citation: n/a, no answer was written
- Notes: "Not enough" was the right verdict, because prepare_url was never retrieved. This is a search miss on an answerable question.

## F10 (repeat 1)

**Question:** What gets cleaned up when I close a session?

**Expected evidence:** src/requests/sessions.py::Session.close; src/requests/adapters.py::HTTPAdapter.close

**Verdict:** true_sufficient | **Recall:** 1.0

When you close a session (for example, by calling `Session.close()` or by exiting a `with` context manager), the session iterates through all of its registered adapters in `self.adapters.values()` and calls their respective `close()` methods [src/requests/sessions.py:883-886][src/requests/sessions.py:508-509][docs/user/advanced.rst:65-104].

Depending on the adapter implementation:
- For an `HTTPAdapter`, calling `close()` disposes of any internal state by clearing its `poolmanager` and any active `proxy_manager` values, which in turn closes any pooled connections [src/requests/adapters.py:555-563]. 
- If a custom adapter inherits from `BaseAdapter` but does not implement its own `close()` method, calling it will raise a `NotImplementedError` [src/requests/adapters.py:153-155].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F11 (repeat 1)

**Question:** How are query parameters set on a session and on a request combined and added to the URL?

**Expected evidence:** src/requests/sessions.py::Session.prepare_request; src/requests/sessions.py::merge_setting; src/requests/models.py::PreparedRequest.prepare_url; src/requests/models.py~~urlencode(result, doseq=True)

**Verdict:** true_sufficient | **Recall:** 1.0

Query parameters set on a session and on a request are combined during the request preparation phase and then appended to the URL. 

### 1. Combining Session and Request Parameters
When a request is made through a session (for example, via `Session.get()` [src/requests/sessions.py:655-671] or `Session.request()` [src/requests/sessions.py:557-653]), the session calls `Session.prepare_request()` [src/requests/sessions.py:511-555]. Within `prepare_request()`, the `params` set on the request and the `params` stored on the session (`self.params`) are combined using the `merge_setting` function [src/requests/sessions.py:511-555]:

```python
params=merge_setting(request.params, self.params)
```

* **Merging Logic (`merge_setting`)**: 
  * If either the session setting or the request setting is `None`, the other setting is returned [src/requests/sessions.py:76-105].
  * If both are mappings (such as dictionaries), they are merged into an `OrderedDict` (or the provided `dict_class`) starting with the session-level parameters, which are then updated with the request-level parameters [src/requests/sessions.py:76-105]. This means method-level parameters override session-level parameters if there are duplicate keys [docs/user/advanced.rst:33-72].
  * Any key whose value is explicitly set to `None` in the request-level parameters is removed from the merged dictionary [src/requests/sessions.py:76-105].

### 2. Adding Parameters to the URL
Once the parameters are merged, the resulting `params` argument is passed along with the URL to `PreparedRequest.prepare()` [src/requests/models.py:424-451], which invokes `PreparedRequest.prepare_url(url, params)` [src/requests/models.py:483-563]. 

Inside `PreparedRequest.prepare_url`:
* If `params` is provided (and not `None`), it is encoded into a query string using `_encode_params(params)` [src/requests/models.py:483-563][src/requests/models.py:150-180]. 
* `_encode_params` handles strings, bytes, or iterable key-value pairs (like dictionaries or lists of 2-tuples), formatting them via `urlencode` (with `doseq=True` to support multivalued query parameters) [src/requests/models.py:150-180].
* If the original URL already contains an existing query string (`query`), the newly encoded parameters (`enc_params`) are appended to it separated by an ampersand (`&`). Otherwise, the encoded parameters become the URL's query string [src/requests/models.py:483-563].
* Finally, the components—including the updated query string—are reassembled via `urlunparse` and requoted using `requote_uri`, and assigned to `self.url` [src/requests/models.py:483-563].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Small gap: a None value removes the key whether it was set on the request or the session, not only on the request.

## F12 (repeat 1)

**Question:** How are hooks set on a session combined with a request's own hooks and attached to the prepared request?

**Expected evidence:** src/requests/sessions.py::Session.prepare_request; src/requests/sessions.py::merge_hooks; src/requests/sessions.py::merge_setting; src/requests/models.py::PreparedRequest.prepare_hooks; src/requests/models.py::RequestHooksMixin.register_hook

**Verdict:** false_sufficient | **Recall:** 0.8

When a request is prepared via a session using `Session.prepare_request(request)`, the session's hooks and the request's own hooks are combined using the `merge_hooks` function [src/requests/sessions.py:511-555][src/requests/sessions.py:108-124]. 

The combining and attachment process works as follows:

1. **Merging Hooks:** 
   The `merge_hooks` function (located in `src/requests/sessions.py`) takes `request_hooks` and `session_hooks` [src/requests/sessions.py:108-124]. 
   - If the `session_hooks` are `None` or the session response hooks are empty (`[]`), it returns the `request_hooks` [src/requests/sessions.py:108-124].
   - If the `request_hooks` are `None` or the request response hooks are empty (`[]`), it returns the `session_hooks` [src/requests/sessions.py:108-124].
   - Otherwise, it merges the settings using `merge_setting(request_hooks, session_hooks, dict_class)` [src/requests/sessions.py:108-124]. As shown in test scenarios, request-level hooks can override session-level hooks depending on how they are merged [tests/test_requests.py:1211-1223].

2. **Preparing and Attaching to the Prepared Request:**
   Inside `Session.prepare_request`, a `PreparedRequest` instance (`p`) is created, and its `prepare` method is called with the output of `merge_hooks(request.hooks, self.hooks)` passed to the `hooks` argument [src/requests/sessions.py:511-555].
   - Within `PreparedRequest.prepare` (located in `src/requests/models.py`), `prepare_hooks(hooks)` is invoked near the end of the preparation steps (after authentication preparation) [src/requests/models.py:424-451].
   - The `PreparedRequest.prepare_hooks` method ensures the hooks input is treated safely (defaulting to an empty dictionary if falsy) and iterates over the events, calling `self.register_hook(event, hooks[event])` [src/requests/models.py:722-729].
   - The `register_hook` method (part of `RequestHooksMixin` in `src/requests/models.py`) validates the event name, checks if the hook is callable or an iterable of callables, and appends or extends them to `self.hooks[event]` on the prepared request [src/requests/models.py:257-270].

- Correct (yes / partly / no): **partly**
- Every claim supported by its citation: Yes, but the key point is hedged.
- Notes: The verdict was really wrong: merge_setting was never retrieved. The answer says request hooks "can" override session hooks "depending on how they are merged". When both sides have response hooks, the request's hooks always replace the session's.

## F13 (repeat 1)

**Question:** With allow_redirects=False, how does the response still know what the next request would be?

**Expected evidence:** src/requests/sessions.py::Session.send; src/requests/sessions.py::SessionRedirectMixin.resolve_redirects; src/requests/models.py::Response.next

**Verdict:** false_sufficient | **Recall:** 0.6666666666666666

When `allow_redirects=False` is passed, `Session.send` still determines what the next request would be by utilizing `self.resolve_redirects` with the parameter `yield_requests=True` [src/requests/sessions.py:752-829]. 

Specifically, inside `Session.send`, when `allow_redirects` is false, the code attempts to get the next request using `resolve_redirects`:
```python
if not allow_redirects:
    try:
        r._next = next(
            self.resolve_redirects(r, request, yield_requests=True, **kwargs)
        )
    except StopIteration:
        pass
```
This stores the resulting `PreparedRequest` onto the response object as `r._next` [src/requests/sessions.py:752-829]. 

The `resolve_redirects` method (located in `SessionRedirectMixin`) determines the redirect target by calling `self.get_redirect_target(resp)` [src/requests/sessions.py:134-152][src/requests/sessions.py:186-307]. If a target exists, it copies the original request (`prepared_request = req.copy()`), normalizes and parses the target URL from the response's `location` header, updates `prepared_request.url`, rebuilds methods and headers if necessary, and—because `yield_requests=True`—yields that `PreparedRequest` instead of sending it [src/requests/sessions.py:186-307].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Counted as a wrong "enough" only because the answer key also required Response.next. That was too strict: the question asks how the response knows, and r._next answers it. The answer doesn't mention the public Response.next property.

## F14 (repeat 1)

**Question:** How do a username and password written inside a URL become an Authorization header?

**Expected evidence:** src/requests/models.py::PreparedRequest.prepare_auth; src/requests/utils.py::get_auth_from_url; src/requests/auth.py::HTTPBasicAuth.__call__; src/requests/auth.py::_basic_auth_str

**Verdict:** false_insufficient | **Recall:** 1.0

_No answer. _

- Correct (yes / partly / no): **no answer**
- Every claim supported by its citation: n/a, no answer was written
- Notes: Wrong "not enough": all the expected code was found by attempt 2. The dependency check then asked for prepare_content_length and, after that, to_native_string. Neither is needed to answer.

## F15 (repeat 1)

**Question:** How do the docs suggest setting up automatic retries for failed connections?

**Expected evidence:** docs/user/advanced.rst~~HTTPAdapter(max_retries=retries)

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the documentation provided, Requests does not retry failed connections by default [docs/user/advanced.rst:1025-1064]. However, you can implement automatic retries by using the `urllib3.util.Retry` class combined with a `requests.Session` and an `HTTPAdapter` [docs/user/advanced.rst:1025-1064].

According to the documentation example found in `docs/user/advanced.rst`, the setup is performed as follows [docs/user/advanced.rst:1025-1064]:

1. Import the necessary classes: `Retry` from `urllib3.util`, `Session` from `requests`, and `HTTPAdapter` from `requests.adapters` [docs/user/advanced.rst:1025-1064].
2. Instantiate a requests `Session` [docs/user/advanced.rst:1025-1064].
3. Create a `Retry` object configuring parameters such as the total number of retries (`total`), a `backoff_factor`, status codes to force retries on (`status_forcelist`), and allowed methods (`allowed_methods`) [docs/user/advanced.rst:1025-1064].
4. Mount the `HTTPAdapter` configured with your `max_retries` (passing the `Retry` instance) onto the session using `s.mount()` for a specific URL prefix (such as `'https://'`) [docs/user/advanced.rst:1025-1064].

Example code provided in the documentation [docs/user/advanced.rst:1025-1064]:
```python
from urllib3.util import Retry
from requests import Session
from requests.adapters import HTTPAdapter

s = Session()
retries = Retry(
    total=3,
    backoff_factor=0.1,
    status_forcelist=[502, 503, 504],
    allowed_methods={'POST'},
)
s.mount('https://', HTTPAdapter(max_retries=retries))
```

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F16 (repeat 1)

**Question:** According to the documentation, how do I stop Requests from using my netrc file?

**Expected evidence:** docs/user/authentication.rst~~setting `trust_env` to `False`

**Verdict:** true_sufficient | **Recall:** 1.0

According to the documentation, usage of the netrc file can be disabled by setting `trust_env` to `False` in a Requests session [docs/user/authentication.rst:33-72]. 

This can be done as follows:
```python
>>> s = requests.Session()
>>> s.trust_env = False
>>> s.get('https://httpbin.org/basic-auth/user/pass')
```
This behavior and usage are documented in `docs/user/authentication.rst` [docs/user/authentication.rst:33-72].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F17 (repeat 1)

**Question:** Which options does the project's pytest configuration set?

**Expected evidence:** pyproject.toml~~--doctest-modules

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the project's `pyproject.toml` file under the `[tool.pytest.ini_options]` section, the pytest configuration sets the following options [pyproject.toml:111-117]:

* `addopts`: Set to `"--doctest-modules"`, which enables running doctests in modules [pyproject.toml:111-117].
* `doctest_optionflags`: Set to `"NORMALIZE_WHITESPACE ELLIPSIS"`, configuring the option flags used during doctest execution [pyproject.toml:111-117].
* `minversion`: Set to `"6.2"`, specifying the minimum required version of pytest [pyproject.toml:111-117].
* `testpaths`: Set to `["tests"]`, defining the directory paths that pytest should search for tests [pyproject.toml:111-117].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F18 (repeat 1)

**Question:** How does Requests slow down outgoing calls to stay under a rate limit?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.

## F19 (repeat 1)

**Question:** Where does Requests resume a partly finished download from where it stopped?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.

## F20 (repeat 1)

**Question:** How long does Requests keep DNS lookups in its cache?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.

## F01 (repeat 2)

**Question:** What does HTTPAdapter.proxy_headers return?

**Expected evidence:** src/requests/adapters.py::HTTPAdapter.proxy_headers

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the provided source code, `HTTPAdapter.proxy_headers` returns a dictionary of headers (`dict[str, str]`) to be added to requests sent through a proxy [src/requests/adapters.py:613-632]. 

Specifically, it works as follows:
- It extracts the username and password from the given proxy URL using `get_auth_from_url(proxy)` [src/requests/adapters.py:613-632].
- If a username is present, it adds a `"Proxy-Authorization"` key to the dictionary, with its value generated by `_basic_auth_str(username, password)` [src/requests/adapters.py:613-632].
- If no username is present, it returns an empty dictionary [src/requests/adapters.py:613-632].

This method is located in `src/requests/adapters.py` under the `HTTPAdapter.proxy_headers` method implementation (lines 613–632) [src/requests/adapters.py:613-632].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F02 (repeat 2)

**Question:** Explain guess_json_utf

**Expected evidence:** src/requests/utils.py::guess_json_utf

**Verdict:** true_sufficient | **Recall:** 1.0

The function `guess_json_utf` is defined in `src/requests/utils.py` [src/requests/utils.py:1008-1037] and is used to determine the UTF encoding of a JSON byte sequence (such as UTF-8, UTF-16, or UTF-32, including variants with byte order marks) [src/requests/utils.py:1008-1037][src/requests/models.py:1091-1124]. 

Here is how it works based on its implementation:

1. **Sample Extraction**: It takes the first 4 bytes of the input data (`data[:4]`) as a sample, relying on the fact that JSON always starts with two ASCII characters [src/requests/utils.py:1008-1037].
2. **BOM Detection**: It checks the sample for standard Byte Order Marks (BOM) using the `codecs` module [src/requests/utils.py:1008-1037]:
   - If the sample matches `codecs.BOM_UTF32_LE` or `codecs.BOM_UTF32_BE`, it returns `"utf-32"` [src/requests/utils.py:1008-1037].
   - If the first 3 bytes match `codecs.BOM_UTF8`, it returns `"utf-8-sig"` [src/requests/utils.py:1008-1037].
   - If the first 2 bytes match `codecs.BOM_UTF16_LE` or `codecs.BOM_UTF16_BE`, it returns `"utf-16"` [src/requests/utils.py:1008-1037].
3. **Null Count Analysis**: If no BOM is present, it counts the occurrences of null bytes (`_null`) in the sample [src/requests/utils.py:1008-1037]:
   - **0 nulls**: Returns `"utf-8"` [src/requests/utils.py:1008-1037].
   - **2 nulls**: Evaluates the positioning of the null bytes to differentiate between big-endian and little-endian UTF-16 (`"utf-16-be"` or `"utf-16-le"`) [src/requests/utils.py:1008-1037].
   - **3 nulls**: Evaluates the positioning of the null bytes to differentiate between big-endian and little-endian UTF-32 (`"utf-32-be"` or `"utf-32-le"`) [src/requests/utils.py:1008-1037].
4. **Fallback**: If the encoding cannot be reliably determined from the pattern of nulls or BOMs, it returns `None` [src/requests/utils.py:1008-1037].

In the context of the Requests library, `guess_json_utf` is called inside `Response.json()` when no explicit encoding is set on the response, helping decode `self.content` properly before passing it to the JSON decoder [src/requests/models.py:1091-1124].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F03 (repeat 2)

**Question:** How is RequestsCookieJar.set_cookie implemented?

**Expected evidence:** src/requests/cookies.py::RequestsCookieJar.set_cookie

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the supplied evidence, `RequestsCookieJar.set_cookie` is implemented in `src/requests/cookies.py` [src/requests/cookies.py:382-389]. 

The method works as follows:
1. It accepts a `cookie` object (of type `Cookie`), along with optional positional (`*args`) and keyword (`**kwargs`) arguments [src/requests/cookies.py:382-389].
2. It checks if the cookie's value is not `None` and is enclosed in double quotes (starting and ending with `"`) [src/requests/cookies.py:382-389].
3. If it is wrapped in double quotes, it removes escaped quotes by replacing `\\"` with an empty string (`""`) in the cookie's value [src/requests/cookies.py:382-389].
4. Finally, it calls and returns the `set_cookie` method of the superclass (`super().set_cookie(cookie, *args, **kwargs)`) [src/requests/cookies.py:382-389].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F04 (repeat 2)

**Question:** How are percent-escapes in a URL cleaned up so the URL is quoted consistently?

**Expected evidence:** src/requests/utils.py::requote_uri; src/requests/utils.py::unquote_unreserved

**Verdict:** true_sufficient | **Recall:** 1.0

Percent-escapes in a URL are cleaned up and quoted consistently using the `requote_uri` function located in `src/requests/utils.py` [src/requests/utils.py:704-723]. 

Here is how the process works:
1. **Unquoting Unreserved Characters:** `requote_uri` first passes the URI through `unquote_unreserved(uri)`, which un-escapes percent-escape sequences that correspond to unreserved characters while leaving reserved, illegal, and non-ASCII bytes encoded [src/requests/utils.py:704-723][src/requests/utils.py:680-701].
2. **Re-quoting:** After unquoting the unreserved characters, `requote_uri` calls `quote()` on the resulting string using a defined set of safe characters (`!#$%&'()*+,/:;=?@[]~`), ensuring that illegal characters are properly quoted without altering reserved or unreserved characters unnecessarily [src/requests/utils.py:704-723].
3. **Handling Invalid URLs:** If an `InvalidURL` exception occurs during the unquoting step (for instance, if there are unquoted percent signs or malformed escape sequences), `requote_uri` falls back to quoting the original URI directly with a slightly different safe set (`!#$&'()*+,/:;=?@[]~`) to ensure that any unquoted percent signs are safely handled (e.g., converting `%ppicture` to `%25ppicture`) [src/requests/utils.py:704-723][tests/test_utils.py:476-493].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F05 (repeat 2)

**Question:** How does Requests handle a file path that points inside a zip archive?

**Expected evidence:** src/requests/utils.py::extract_zipped_paths

**Verdict:** true_sufficient | **Recall:** 1.0

Requests handles a file path pointing inside a zip archive using the `extract_zipped_paths` function located in `src/requests/utils.py` [src/requests/utils.py:290-325]. 

Here is how the implementation works step-by-step:

1. **Path Validation Check:** The function first checks if the provided `path` already exists using `os.path.exists(path)`. If it is already a valid path, it returns the path unchanged [src/requests/utils.py:290-325].
2. **Archive and Member Separation:** If the path does not exist, it splits the path into an `archive` and a `member` using `os.path.split(path)` [src/requests/utils.py:290-325]. It iteratively splits the archive portion further if the archive path does not exist, appending the prefix to the member name until a valid archive path is found or the prefix is empty [src/requests/utils.py:290-325].
3. **Zip Verification:** It checks whether the identified archive path is a valid zip file using `zipfile.is_zipfile(archive)`. If it is not a valid zip file, it returns the original path unchanged [src/requests/utils.py:290-325].
4. **Member Verification:** It opens the zip archive with `zipfile.ZipFile(archive)` and checks if the `member` exists in the archive's file list via `zip_file.namelist()`. If the member is not found, it returns the original path unchanged [src/requests/utils.py:290-325].
5. **Extraction:** If both the archive and the member are valid, it determines the file suffix using `os.path.splitext` and creates a temporary file using `tempfile.mkstemp(suffix=suffix)` [src/requests/utils.py:290-325]. It then writes the contents of the zip member (read via `zip_file.read(member)`) into the temporary file descriptor, closes the descriptor, and returns the path of the newly extracted temporary copy [src/requests/utils.py:290-325].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes, apart from one wording slip.
- Notes: It says the prefix is appended to the member name. It is actually put in front.

## F06 (repeat 2)

**Question:** How are the Link headers of a response parsed and made available?

**Expected evidence:** src/requests/models.py::Response.links; src/requests/utils.py::parse_header_links

**Verdict:** true_sufficient | **Recall:** 1.0

The Link headers of a response are parsed and made available through a combination of a utility function and a response property:

1. **Retrieving and Parsing the Header:**
   The `Response.links` property (located in `src/requests/models.py`) checks the response headers for a `"link"` entry [src/requests/models.py:1126-1142]. If a link header exists, its value is passed to the `parse_header_links` function (located in `src/requests/utils.py`) [src/requests/models.py:1126-1142][src/requests/utils.py:965-999]. 

2. **How `parse_header_links` Works:**
   * It strips leading and trailing whitespace and specific characters (`' "`) from the header value [src/requests/utils.py:965-999].
   * It splits the value by commas followed by optional spaces and a opening angle bracket (`, *<`) to separate individual links [src/requests/utils.py:965-999].
   * For each link, it splits the URL from its parameters using a semicolon (`;`) [src/requests/utils.py:965-999].
   * The URL is cleaned of surrounding angle brackets, spaces, and quotes, and stored in a dictionary under the `"url"` key [src/requests/utils.py:965-999].
   * It iterates through any remaining parameters, splitting each by an equals sign (`=`) to extract parameter keys and values, which are also cleaned and added to the link dictionary [src/requests/utils.py:965-999].
   * Finally, a list of these parsed link dictionaries is returned [src/requests/utils.py:965-999].

3. **Making Links Available on the Response:**
   Back in `Response.links`, the list of parsed links is iterated over [src/requests/models.py:1126-1142]. For each link dictionary, a key is determined by checking for a `"rel"` attribute or falling back to the `"url"` [src/requests/models.py:1126-1142]. If a key is found, it is mapped to the link dictionary inside a `resolved_links` dictionary, which is then returned to the user [src/requests/models.py:1126-1142].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F07 (repeat 2)

**Question:** Where does the library measure how long a request took?

**Expected evidence:** src/requests/sessions.py::Session.send

**Verdict:** true_sufficient | **Recall:** 1.0

The library measures how long a request took within the `Session.send` method located in `src/requests/sessions.py` [src/requests/sessions.py:752-829]. 

Specifically, the timing works as follows:
1. Before sending the request via the transport adapter, it records the approximate start time using `preferred_clock()` and assigns it to the `start` variable [src/requests/sessions.py:752-829].
2. It calls `adapter.send(request, **kwargs)` to execute the network request [src/requests/sessions.py:752-829].
3. After the adapter returns the response, it calls `preferred_clock()` again and subtracts the `start` time to calculate the total elapsed time [src/requests/sessions.py:752-829].
4. It stores this duration on the response object by assigning a `timedelta` representing the elapsed seconds to `r.elapsed` [src/requests/sessions.py:752-829].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F08 (repeat 2)

**Question:** Why does an error response count as false in an if statement?

**Expected evidence:** src/requests/models.py::Response.__bool__

**Verdict:** true_sufficient | **Recall:** 1.0

An error response evaluates as `false` in a boolean context because the `Response` class implements the `__bool__` (and `__nonzero__`) special methods, which delegate their return value to the `Response.ok` property [src/requests/models.py:837-845][src/requests/models.py:847-855]. 

Here is how the implementation works:
- The `Response.__bool__` and `Response.__nonzero__` methods return the boolean value of `self.ok` [src/requests/models.py:837-845][src/requests/models.py:847-855].
- The `Response.ok` property attempts to call `self.raise_for_status()` [src/requests/models.py:861-874]. If an `HTTPError` is raised (which happens when the status code falls into the 4xx client error or 5xx server error ranges), `Response.ok` catches the exception and returns `False` [src/requests/models.py:861-874][src/requests/models.py:1144-1171]. Otherwise, it returns `True` [src/requests/models.py:861-874].

This implementation is located in `src/requests/models.py` within the `Response` class methods `__bool__` (lines 837–845), `__nonzero__` (lines 847–855), and the `ok` property (lines 861–874) [src/requests/models.py:837-845][src/requests/models.py:847-855][src/requests/models.py:861-874].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F09 (repeat 2)

**Question:** What goes wrong if I leave the http:// off an address?

**Expected evidence:** src/requests/models.py::PreparedRequest.prepare_url

**Verdict:** true_insufficient | **Recall:** 0.0

_No answer. _

- Correct (yes / partly / no): **no answer**
- Every claim supported by its citation: n/a, no answer was written
- Notes: "Not enough" was the right verdict, because prepare_url was never retrieved. This is a search miss on an answerable question.

## F10 (repeat 2)

**Question:** What gets cleaned up when I close a session?

**Expected evidence:** src/requests/sessions.py::Session.close; src/requests/adapters.py::HTTPAdapter.close

**Verdict:** true_sufficient | **Recall:** 1.0

When you close a session (or exit a session context manager), the session iterates through all of its adapters stored in `self.adapters` and calls their respective `close()` methods [src/requests/sessions.py:883-886][src/requests/sessions.py:508-509][docs/user/advanced.rst:65-104]. 

Specifically, for `HTTPAdapter`, closing the adapter disposes of any internal state by clearing the `poolmanager` and any active `proxy_manager`, which closes any pooled connections [src/requests/adapters.py:555-563].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F11 (repeat 2)

**Question:** How are query parameters set on a session and on a request combined and added to the URL?

**Expected evidence:** src/requests/sessions.py::Session.prepare_request; src/requests/sessions.py::merge_setting; src/requests/models.py::PreparedRequest.prepare_url; src/requests/models.py~~urlencode(result, doseq=True)

**Verdict:** false_insufficient | **Recall:** 1.0

_No answer. _

- Correct (yes / partly / no): **no answer**
- Every claim supported by its citation: n/a, no answer was written
- Notes: Wrong "not enough": all the expected code was found. The dependency check still asked for to_key_val_list and PreparedRequest.prepare, and no attempts were left.

## F12 (repeat 2)

**Question:** How are hooks set on a session combined with a request's own hooks and attached to the prepared request?

**Expected evidence:** src/requests/sessions.py::Session.prepare_request; src/requests/sessions.py::merge_hooks; src/requests/sessions.py::merge_setting; src/requests/models.py::PreparedRequest.prepare_hooks; src/requests/models.py::RequestHooksMixin.register_hook

**Verdict:** true_sufficient | **Recall:** 1.0

When a request is prepared via a session (`Session.prepare_request`), the session's hooks and the request's own hooks are combined using the `merge_hooks` function [src/requests/sessions.py:511-555][src/requests/sessions.py:108-124]. 

The combining and attachment process works as follows:

1. **Hook Merging (`merge_hooks`)**:
   - Located in `src/requests/sessions.py`, `merge_hooks` takes `request_hooks` and `session_hooks` [src/requests/sessions.py:108-124].
   - If `session_hooks` is `None` or its response hook list is empty (`[]`), it returns the `request_hooks` [src/requests/sessions.py:108-124].
   - If `request_hooks` is `None` or its response hook list is empty, it returns the `session_hooks` [src/requests/sessions.py:108-124].
   - Otherwise, it merges them using `merge_setting`, which combines the mapping dictionaries (defaulting to an `OrderedDict`) and updates them with the request-specific settings [src/requests/sessions.py:108-124][src/requests/sessions.py:76-105].

2. **Prepared Request Attachment (`prepare` and `prepare_hooks`)**:
   - Inside `Session.prepare_request`, the resulting merged hooks are passed into the `PreparedRequest.prepare` method via the `hooks` parameter [src/requests/sessions.py:511-555][src/requests/models.py:424-451].
   - `PreparedRequest.prepare` invokes `self.prepare_hooks(hooks)` after authentication preparation [src/requests/models.py:424-451].
   - `PreparedRequest.prepare_hooks` (located in `src/requests/models.py`) defaults the hooks to an empty dictionary if they evaluate to False-y, and then iterates through each event to register them via `self.register_hook(event, hooks[event])` [src/requests/models.py:722-729].
   - `RequestHooksMixin.register_hook` verifies that the event is supported and appends valid callables or extends the hook list for the given event in `self.hooks` [src/requests/models.py:257-270].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F13 (repeat 2)

**Question:** With allow_redirects=False, how does the response still know what the next request would be?

**Expected evidence:** src/requests/sessions.py::Session.send; src/requests/sessions.py::SessionRedirectMixin.resolve_redirects; src/requests/models.py::Response.next

**Verdict:** false_sufficient | **Recall:** 0.6666666666666666

When `allow_redirects=False` is passed, the response still knows what the next request would be because `Session.send` explicitly invokes `self.resolve_redirects` with `yield_requests=True` [src/requests/sessions.py:752-829]. 

Specifically, in `Session.send` (located in `src/requests/sessions.py`), if `allow_redirects` is false, the code executes the following block [src/requests/sessions.py:752-829]:

```python
if not allow_redirects:
    try:
        r._next = next(
            self.resolve_redirects(r, request, yield_requests=True, **kwargs)
        )
    except StopIteration:
        pass
```

Inside `SessionRedirectMixin.resolve_redirects` (also in `src/requests/sessions.py`), when `yield_requests=True`, the generator computes and yields the next prepared request (`req`) instead of sending it automatically [src/requests/sessions.py:186-307]. This retrieved `PreparedRequest` is then stored on the response object as the `_next` property (`r._next`), allowing manual inspection or following of the redirect later [src/requests/sessions.py:752-829][HISTORY.md:705-744].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Same answer key problem as repeat 1.

## F14 (repeat 2)

**Question:** How do a username and password written inside a URL become an Authorization header?

**Expected evidence:** src/requests/models.py::PreparedRequest.prepare_auth; src/requests/utils.py::get_auth_from_url; src/requests/auth.py::HTTPBasicAuth.__call__; src/requests/auth.py::_basic_auth_str

**Verdict:** false_sufficient | **Recall:** 0.75

Based on the provided source code, credentials inside a URL are extracted and converted into an Authorization header through the following mechanisms:

1. **Extracting Credentials from a URL:**
   The function `get_auth_from_url(url)` parses the given URL using `urlparse` to extract authentication components (`username` and `password`) [src/requests/utils.py:1070-1084]. It also unquotes these components using `unquote` [src/requests/utils.py:1070-1084]. If attributes are missing or cause an error, it defaults to empty strings [src/requests/utils.py:1070-1084]. This extraction process is utilized when handling proxy headers in adapter configurations (`HTTPAdapter.proxy_headers`) [src/requests/adapters.py:613-632] and when rebuilding proxies during redirects (`SessionRedirectMixin.rebuild_proxies`) [src/requests/sessions.py:334-368].

2. **Formatting into an Authorization String:**
   Once the username and password are obtained, they are converted into a Basic Authentication header string via the `_basic_auth_str(username, password)` function [src/requests/auth.py:34-75]. 
   - It performs runtime checks to ensure strings or bytes are used, issuing deprecation warnings for non-string types [src/requests/auth.py:34-75].
   - It encodes the username and password into `latin1` if they are passed as `str` objects [src/requests/auth.py:34-75].
   - It joins the username and password with a colon (`b":".join((username, password))`), base64-encodes the result using `b64encode`, strips any extra whitespace, converts it to a native string, and prepends `"Basic "` [src/requests/auth.py:34-75].

3. **Assigning the Header to a Request:**
   For standard requests, `HTTPBasicAuth.__call__` assigns this formatted string directly to the request headers dictionary under the `"Authorization"` key [src/requests/auth.py:111-113]:
   ```python
   r.headers["Authorization"] = _basic_auth_str(self.username, self.password)
   ```
   Similarly, proxy authorization headers are assigned under `"Proxy-Authorization"` by `HTTPProxyAuth.__call__` [src/requests/auth.py:119-121], `HTTPAdapter.proxy_headers` [src/requests/adapters.py:613-632], and `SessionRedirectMixin.rebuild_proxies` [src/requests/sessions.py:334-368].

- Correct (yes / partly / no): **partly**
- Every claim supported by its citation: Yes, but a step is missing.
- Notes: The verdict was really wrong: PreparedRequest.prepare_auth was never retrieved. The answer never says that prepare_auth takes the credentials from the request's URL when no auth is given. It only mentions get_auth_from_url being used for proxies.

## F15 (repeat 2)

**Question:** How do the docs suggest setting up automatic retries for failed connections?

**Expected evidence:** docs/user/advanced.rst~~HTTPAdapter(max_retries=retries)

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the documentation provided in `docs/user/advanced.rst`, the docs suggest setting up automatic retries by utilizing the `urllib3.util.Retry` class along with a `requests.Session` and `requests.adapters.HTTPAdapter` [docs/user/advanced.rst:1025-1064]. 

Specifically, the setup involves the following steps:
1. Instantiate a `requests.Session` object [docs/user/advanced.rst:1025-1064].
2. Create a `urllib3.util.Retry` object configured with options such as the total number of retries, a backoff factor, status codes to force a retry on, and allowed methods [docs/user/advanced.rst:1025-1064].
3. Create an instance of `HTTPAdapter` passing the `Retry` object to the `max_retries` parameter [docs/user/advanced.rst:1025-1064].
4. Mount the adapter to the session for a specific URL prefix using the session's `mount()` method [docs/user/advanced.rst:1025-1064].

An example of this implementation from the documentation is:

```python
from urllib3.util import Retry
from requests import Session
from requests.adapters import HTTPAdapter

s = Session()
retries = Retry(
    total=3,
    backoff_factor=0.1,
    status_forcelist=[502, 503, 504],
    allowed_methods={'POST'},
)
s.mount('https://', HTTPAdapter(max_retries=retries))
```

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F16 (repeat 2)

**Question:** According to the documentation, how do I stop Requests from using my netrc file?

**Expected evidence:** docs/user/authentication.rst~~setting `trust_env` to `False`

**Verdict:** true_sufficient | **Recall:** 1.0

According to the documentation, usage of the netrc file can be disabled by setting `trust_env` to `False` in a Requests session [docs/user/authentication.rst:33-72]. 

This can be done as follows:
```python
>>> s = requests.Session()
>>> s.trust_env = False
>>> s.get('https://httpbin.org/basic-auth/user/pass')
```
This behavior and usage instruction is documented in `docs/user/authentication.rst` [docs/user/authentication.rst:33-72].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F17 (repeat 2)

**Question:** Which options does the project's pytest configuration set?

**Expected evidence:** pyproject.toml~~--doctest-modules

**Verdict:** true_sufficient | **Recall:** 1.0

Based on the project's `pyproject.toml` file, the pytest configuration sets the following options under the `[tool.pytest.ini_options]` section [pyproject.toml:111-117]:

* `addopts = "--doctest-modules"`: Adds command-line options to run doctests in modules [pyproject.toml:111-117].
* `doctest_optionflags = "NORMALIZE_WHITESPACE ELLIPSIS"`: Sets the default doctest option flags to normalize whitespace and enable ellipsis matching [pyproject.toml:111-117].
* `minversion = "6.2"`: Specifies the minimum required version of pytest as `6.2` [pyproject.toml:111-117].
* `testpaths = ["tests"]`: Specifies that pytest should look in the `tests` directory for tests [pyproject.toml:111-117].

- Correct (yes / partly / no): **yes**
- Every claim supported by its citation: Yes
- Notes: Matches the reference answer and the code.

## F18 (repeat 2)

**Question:** How does Requests slow down outgoing calls to stay under a rate limit?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.

## F19 (repeat 2)

**Question:** Where does Requests resume a partly finished download from where it stopped?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.

## F20 (repeat 2)

**Question:** How long does Requests keep DNS lookups in its cache?

**Expected evidence:** (unanswerable)

**Verdict:** true_insufficient | **Recall:** None

_No answer. _

- Correct (yes / partly / no): **correctly not answered**
- Every claim supported by its citation: n/a, no answer was written
- Notes: The repository has no such feature.
