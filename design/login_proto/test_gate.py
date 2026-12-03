import requests, sys, json, time
def probe(base, label):
    print("==", label)
    s = requests.Session(); s.trust_env = False
    paths = [("GET","/"),("GET","/config"),("GET","/gradio_api/info"),("GET","/gradio_api/openapi.json"),("GET","/gradio_api/file=/tmp/login_proto/data/secret.txt"),
      ("GET","/gradio_api/file/tmp/login_proto/data/secret.txt"),("POST","/gradio_api/queue/join"),("GET","/gradio_api/queue/data?session_hash=x"),("POST","/gradio_api/call/echo"),
      ("POST","/gradio_api/run/echo"),("POST","/gradio_api/component_server"),("POST","/gradio_api/upload"),("GET","/gradio_api/heartbeat/abc"),("GET","/user"),("GET","/token"),("GET","/app_id"),
      ("GET","/theme.css"),("GET","/static/img/logo.svg"),("GET","/assets/index-C5ocWp53.js"),("GET","/manifest.json"),("GET","/robots.txt"),("GET","/gradio_api/mcp/sse"),("GET","/monitoring"),("GET","/svelte/svelte.js")]
    leaks = []
    for m, p in paths:
        r = s.request(m, base + p, allow_redirects=False, json={} if m == "POST" else None, headers={"Accept": "application/json"}, stream=True, timeout=4)
        r.close(); flag = "" if r.status_code in (401, 302, 403, 307) else "  <-- ANSWERED"
        if flag: leaks.append(p)
        print(f"  {m:4} {p[:60]:60} {r.status_code}{flag}")
    # HTML navigation
    r = s.get(base + "/", headers={"Accept": "text/html"}, allow_redirects=False); print("  browser GET / ->", r.status_code, r.headers.get("location"))
    return leaks
if __name__ == "__main__":
    print("LEAKS baseline auth=:", probe("http://127.0.0.1:7802", "gradio auth="))
    print("LEAKS gate:", probe("http://127.0.0.1:7801", "own gate"))
