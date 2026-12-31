import os,sys,types,tempfile,time,re,importlib
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp=tempfile.mkdtemp(); os.environ["TEMP"]=tmp; os.environ["APPDATA"]=tmp
S=os.path.join(tmp,"REAPER","Scripts"); os.makedirs(S)
# --- NVDA fals
spus=[];bip=[]
def mod(n,**k):
    m=types.ModuleType(n); m.__dict__.update(k); sys.modules[n]=m; return m
class L:
    def error(s,m): print("LOG",m); raise SystemExit(1)
    exception=error
app=types.SimpleNamespace(appModule=types.SimpleNamespace(appName="reaper"))
mod("logHandler",log=L()); mod("api",getForegroundObject=lambda:app)
class GP:
    def __init__(s,*a,**k):pass
    def terminate(s):pass
mod("globalPluginHandler",GlobalPlugin=GP)
mod("queueHandler",eventQueue=None,queueFunction=lambda q,f,*a:f(*a))
mod("tones",beep=lambda *a:bip.append(a)); mod("ui",message=spus.append)
later=[]
mod("wx",CallLater=lambda ms,f:later.append(f))
mod("scriptHandler",script=lambda **k:(lambda f:f))
scoase=[]
class A:
    def __init__(s,n):s.name=n
    def requestRemove(s):scoase.append(s.name)
mod("addonHandler",getCodeAddon=lambda:1/0,getAvailableAddons=lambda:(A(n) for n in["distorsReaper","altul","timpReaper"]))
# --- startup vechi, cel real + ceva strain
SU=os.path.join(S,"__startup.lua")
open(SU,"wb").write(b"-- al altcuiva \xff\nprint(1)\n")
sys.path.insert(0,R+"/addon/globalPlugins"); sys.path.insert(0,R+"/addon")
import unelteReaper
g=unelteReaper.GlobalPlugin(); time.sleep(.3); g._opreste.set(); time.sleep(.1)
st=open(SU,"rb").read()
assert st.startswith(b"-- al altcuiva \xff\nprint(1)\n") and st.count(b"Unelte REAPER.lua]]")==1,st
unelteReaper.instalare.pune_in_reaper(); assert open(SU,"rb").read()==st
import installTasks; assert not hasattr(installTasks,"onInstall")
os.remove(SU); unelteReaper.instalare.pune_in_reaper(); assert open(SU).read().count("Unelte REAPER.lua]]")==1; open(SU,"wb").write(st)
os.environ["APPDATA"]=tmp+"/nimic"; unelteReaper.instalare.pune_in_reaper(); unelteReaper.instalare.scoate_din_reaper(); os.environ["APPDATA"]=tmp
# --- REAPER fals
import lupa.lua54 as lupa
def porneste():
    lua=lupa.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''W={t=0,state=0,pos=0,cur=0,peaks={M=0,A=0,B=0},hold={M=-1.5,A=-1.5,B=-1.5},vol={M=1,A=1,B=1},arm={A=0,B=0},scos={}}
    names={A="Pian",B=""}; local tr={"A","B"}
    reaper={time_precise=function() return W.t end,GetPlayState=function() return W.state end,GetPlayPosition=function() return W.pos end,
    GetCursorPosition=function() return W.cur end,GetMasterTrack=function() return "M" end,CountTracks=function() return 2 end,GetTrack=function(_,i) return tr[i+1] end,
    Track_GetPeakInfo=function(p) return W.peaks[p] end,Track_GetPeakHoldDB=function(p) return W.hold[p] end,
    GetMediaTrackInfo_Value=function(p,k) if k=="D_VOL" then return W.vol[p] elseif k=="I_NCHAN" then return 2.0 elseif k=="I_RECARM" then return W.arm[p] else return 0.0 end end,
    GetSetMediaTrackInfo_String=function(p) return true,names[p] end,Master_GetPlayRate=function() return 1 end,GetProjectLength=function() return 210 end,
    GetResourcePath=function() return RP end,AddRemoveReaScript=function(a,s,c) W.scos[#W.scos+1]=c return 1 end,
    set_action_options=function() end,defer=function(f) W.next=f end}''')
    lua.globals().RP=os.path.join(tmp,"REAPER")
    lua.execute(open(R+"/addon/globalPlugins/unelteReaper/Unelte REAPER.lua",encoding="utf-8").read())
    return lua.globals().W
W=porneste()
assert len(W.scos)==0
def merge(sec,f=None):
    n0=len(spus)
    for _ in range(int(sec*30)):
        W.t+=1/30
        if W.state==1: W.pos+=1/30
        if f:f()
        W.next(); g._citeste_noi()
    return spus[n0:]
class Ge:
    def send(s):spus.append("SEND")
P=W.peaks
def nivel(m,a,b): P.M,P.A,P.B=m,a,b
def ok(ce,x): print(ce,"->",x)
W.state=1; nivel(2,2,2); r=merge(10); ok("oprit la start, tace",r); assert r==[]
g.script_distors(Ge()); r=merge(7); ok("pornit, distorsioneaza continuu",r); assert r[0]=="Detectorul de distors pornit" and len(r)==3 and "pista Pian cu 7" in r[1] and "pista 2" in r[1]
W.vol.M=.4; nivel(.5,.5,.3); r=merge(22); ok("volum scazut",r); assert not any("Distors" in x for x in r) and len(r)==3 and r[0].startswith("Poți urca pista Pian cu 6 dB")
assert (1200,80) in bip and (500,80) in bip
W.hold.M=-.1; merge(1); W.hold.M=.03; r=merge(1); ok("varf scurt prins doar de memorie",r); assert r==["Distors pe master, scade volumul cu 3 dB"]
W.arm.A=1; P.A=3; r=merge(3); assert r==[]
# distors si timp in acelasi pas: nu se pierde nimic
g.script_timp(Ge()); r=merge(6); ok("timp pornit",r); assert r==["Timpul la derulare pornit"]
W.pos=65; merge(.35); P.M=1.5; r=merge(.3); ok("doua deodata",r); assert len(r)==2
P.M=.5
g.script_distors(Ge()); g.script_info(Ge()); r=merge(.5); ok("doua comenzi repezi",r); assert len(r)==2 and "din 3 minute și 30 de secunde" in r[1]
for f in later: f()
assert not any("nu rulează" in x for x in spus)
W.state=0; W.cur=30; merge(1); W.cur=3725; r=merge(1); ok("derulare oprit",r); assert r==["1 oră, 2 minute și 5 secunde"]
# redeschidere REAPER: din nou oprit
W=porneste(); P=W.peaks; W.state=1; nivel(2,2,2); W.cur=9; r=merge(8); ok("REAPER redeschis",r); assert r==[]
app.appModule.appName="notepad"; g.script_info(Ge()); assert spus[-1]=="SEND"
installTasks.onUninstall(); st=open(SU,"rb").read(); assert b"Unelte" not in st and st.startswith(b"-- al altcuiva"); print("TOATE OK")
