import requests, json, time
B="http://127.0.0.1:7801"
s=requests.Session(); s.trust_env=False
bad=s.post(B+"/login",json={"user":"studio","password":"nope"}); print("wrong pw:",bad.status_code,bad.text)
ok=s.post(B+"/login",json={"user":"studio","password":"correct horse"},headers={"X-Forwarded-Proto":"https"}); print("right pw:",ok.status_code,ok.text)
print("Set-Cookie:",ok.headers.get("set-cookie"))
print("URL/body has password?", "correct" in ok.url or "correct" in ok.text)
c=requests.Session(); c.trust_env=False; c.cookies.set("vs_session",s.cookies.get("vs_session"))
for p in ["/config","/gradio_api/file=/tmp/login_proto/data/secret.txt","/gradio_api/info"]:
    r=c.get(B+p); print("authed",p,r.status_code,r.text[:30].replace("\n"," "))
print("forged cookie:",requests.get(B+"/config",cookies={"vs_session":"x"},proxies={"http":None}).status_code)
print("cross-origin login:",requests.post(B+"/login",json={"user":"studio","password":"correct horse"},headers={"Origin":"https://evil.example"}).status_code)
print("open redirect next=//evil:",requests.post(B+"/login?next=//evil.example",json={"user":"studio","password":"correct horse"}).json())
print("logout ->",c.get(B+"/logout",allow_redirects=False).status_code, "then /config", c.get(B+"/config").status_code)
