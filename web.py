from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from login import LoginError

router = APIRouter()


class Start(BaseModel):
    phone: str = Field(max_length=16)
    mode: str = Field(max_length=10)


class Verify(BaseModel):
    id: str = Field(max_length=64)
    code: str = Field("", max_length=12)
    password: str = Field("", max_length=256)


PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ELARA Login</title><style>body{font:16px system-ui;background:#111;color:#eee;max-width:24rem;margin:auto;padding:1rem}
input,select,button{width:100%;box-sizing:border-box;padding:.7rem;margin:.3rem 0;font:inherit}</style>
<h2>ELARA USERBOT</h2><p>Log in only with your own account. A string session gives full access: never share it.
It is sent to your Telegram Saved Messages, not shown here.</p>
<select id="mode"><option value="telethon">Telethon string session</option>
<option value="pyrogram">Pyrogram string session</option><option value="userbot">Start userbot (.help, .ping)</option></select>
<input id="phone" placeholder="+919876543210" inputmode="tel"><button id="send">Send code</button>
<input id="code" placeholder="Telegram code" inputmode="numeric" hidden>
<input id="password" type="password" placeholder="2FA password" hidden>
<button id="check" hidden>Verify</button><p id="msg" role="status"></p>
<script>
const $=i=>document.getElementById(i);let id;
async function post(url,body){const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Invalid input");return d}
function run(button,fn){button.onclick=async()=>{button.disabled=true;$("msg").textContent="Please wait…";
try{await fn()}catch(e){$("msg").textContent=e.message}button.disabled=false}}
run($("send"),async()=>{id=(await post("/api/login/start",{phone:$("phone").value.trim(),mode:$("mode").value})).id;
$("code").hidden=$("check").hidden=false;$("msg").textContent="Code sent. Check Telegram."});
run($("check"),async()=>{const d=await post("/api/login/verify",{id,code:$("code").value,password:$("password").value});
$("password").value="";if(d.status==="password"){$("password").hidden=false;$("msg").textContent="Enter your 2FA password."}
else{$("code").value="";$("code").hidden=$("password").hidden=$("check").hidden=true;
$("msg").textContent=$("mode").value==="userbot"?"Userbot started. Send .help in any chat.":"Done. Check Saved Messages."}});
</script>"""


@router.get("/", response_class=HTMLResponse)
async def page():
    return PAGE


@router.post("/api/login/start")
async def start(body: Start, request: Request):
    try:
        return {"id": await request.app.state.logins.start(body.phone, body.mode)}
    except LoginError as exc:
        raise HTTPException(400, str(exc)) from None


@router.post("/api/login/verify")
async def verify(body: Verify, request: Request):
    try:
        return {"status": await request.app.state.logins.verify(body.id, body.code, body.password)}
    except LoginError as exc:
        raise HTTPException(400, str(exc)) from None
