"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle, ArrowRight, BarChart3, Bell, CalendarDays, Check,
  ChevronRight, CircleHelp, Clapperboard, Clock3, CloudOff, Database,
  FileText, Film, Folder, Grid2X2, LockKeyhole, Menu, Moon, Play,
  Plus, RefreshCcw, Search, Send, Settings, ShieldCheck, Sun, X
} from "lucide-react";

type Channel = { id: string; channel_id: string; display_name: string; connection_state: string };
type Video = { id: string; title: string; state: string; created_at: string; language: string; channel_id: string | null };
type StudioProps = { userEmail: string | null; configured: boolean; channels: Channel[]; videos: Video[] };
type Page = "dashboard"|"studio"|"preview"|"calendar"|"library"|"analytics"|"publishing"|"settings";
const NAV = [
  {id:"dashboard",name:"Dashboard",Icon:Grid2X2},
  {id:"studio",name:"Production Studio",Icon:Clapperboard},
  {id:"preview",name:"Video Preview",Icon:Play},
  {id:"calendar",name:"Editorial Calendar",Icon:CalendarDays},
  {id:"library",name:"Media Library",Icon:Folder},
  {id:"analytics",name:"Analytics",Icon:BarChart3},
  {id:"publishing",name:"Publishing Center",Icon:Send},
  {id:"settings",name:"Settings",Icon:Settings}
] as const;
const STAGES = ["Idea","Script","Assets","Voice","Editing","QA","Scheduled","Published"];
const statusNames:Record<string,string> = {
  draft:"Planned", research:"In production", script:"In production", assets:"In production", narration:"In production",
  editing:"In production", qa:"In review", approval_required:"In review", approved:"Approved",
  uploading:"Uploading", scheduled:"Scheduled", published:"Published", rejected:"Rejected", failed:"Failed"
};
function pageFromHash():Page {
  const value=typeof window!=="undefined"?window.location.hash.slice(1).split("/")[0]:"";
  return NAV.find(p=>p.id===value)?.id || "dashboard";
}
function statusOf(v:Video) { return statusNames[v.state] || "Planned"; }
function stageOf(v:Video) {
  const mapping:Record<string,string> = {
    draft:"Idea",research:"Idea",script:"Script",assets:"Assets",narration:"Voice",
    editing:"Editing",qa:"QA",approval_required:"QA",approved:"QA",
    uploading:"Scheduled",scheduled:"Scheduled",published:"Published"
  };
  return mapping[v.state] || "Idea";
}
function Empty({title,description}: {title:string;description:string}) {
  return <div className="empty-state"><span className="empty-icon"><Film size={23}/></span>
    <h3>{title}</h3><p>{description}</p></div>;
}
function Head({eyebrow,title,description,actions}:{eyebrow:string;title:string;description:string;actions?:React.ReactNode}) {
  return <header className="page-head"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>
    {actions?<div className="head-actions">{actions}</div>:null}</header>;
}
const formatDate=(s:string)=>new Intl.DateTimeFormat("en-IN",{day:"numeric",month:"short",timeZone:"Asia/Kolkata"}).format(new Date(s));
function Tone({state}:{state:string}) {
 const tone=state==="published"?"green":state==="scheduled"?"blue":state==="rejected"||state==="failed"?"red":state==="approval_required"||state==="qa"?"amber":"violet";
 return <span className={`badge ${tone}`}><i/>{statusNames[state]||"Planned"}</span>;
}

export default function CreatorOSStudio({userEmail,configured,channels,videos}:StudioProps) {
  const [page,setPage]=useState<Page>("dashboard");
  const [theme,setTheme]=useState<"dark"|"light">("dark");
  const [mobile,setMobile]=useState(false);
  const [filter,setFilter]=useState("all");
  const [channel,setChannel]=useState("all");
  const [query,setQuery]=useState("");
  const [month,setMonth]=useState(()=>new Date().toISOString().slice(0,7));
  const [notice,setNotice]=useState("");
  useEffect(()=>{
    const onHash=()=>{setPage(pageFromHash());setMobile(false);};
    onHash(); window.addEventListener("hashchange",onHash);
    try {const saved=localStorage.getItem("macdots.studio.theme");if(saved==="light"||saved==="dark")setTheme(saved);}catch{}
    return ()=>window.removeEventListener("hashchange",onHash);
  },[]);
  function switchTheme(){const next=theme==="dark"?"light":"dark";setTheme(next);try{localStorage.setItem("macdots.studio.theme",next);}catch{}}
  function navigateTo(value:Page){setPage(value);window.location.hash=value;setMobile(false);setNotice("");}
  const selected=useMemo(()=>videos.filter(v=>
    (channel==="all"||v.channel_id===channel) &&
    (filter==="all"||v.state===filter) &&
    (v.title+" "+v.state).toLowerCase().includes(query.toLowerCase())
  ),[videos,channel,filter,query]);
  const stats=[
    {label:"Planned",n:videos.filter(v=>v.state==="draft").length,desc:"Ideas ready to take shape"},
    {label:"In production",n:videos.filter(v=>["research","script","assets","narration","editing","qa","approval_required"].includes(v.state)).length,desc:"Moving through your studio"},
    {label:"Scheduled",n:videos.filter(v=>v.state==="scheduled").length,desc:"Verified scheduled records"},
    {label:"Published",n:videos.filter(v=>v.state==="published").length,desc:"Verified publishing receipts"}
  ];
  const ready=Boolean(configured&&userEmail);
  const newVideo=()=>setNotice("Draft creation is locked until the dedicated MacDots database and owner-scoped API are verified.");
  const newButton=<button className="button primary" onClick={newVideo}><Plus size={15}/> New video</button>;
  const videoGrid=selected.length?<div className="video-grid">{selected.map(v=><button type="button" key={v.id} className="video-card" onClick={()=>{navigateTo("preview");setNotice(`Video: ${v.title}. Production edits are not enabled yet.`);}}>
    <div className="thumbnail"><div className="thumbnail-placeholder"><Film size={26}/><span>Private video project</span></div><span className="format-tag">9:16 · SHORT</span></div>
    <div className="video-card-body"><div className="video-card-meta">{channels.find(c=>c.id===v.channel_id)?.display_name||"No channel selected"}<span className="language">{v.language.toUpperCase()}</span></div><h3>{v.title}</h3><div className="video-card-footer"><Tone state={v.state}/><span>{formatDate(v.created_at)}</span></div></div>
  </button>)}</div>:<Empty title="Your next story starts here" description="No video projects are connected to this account yet. The private CreatorOS library is intentionally not imported."/>;
  const section=(name:string,desc:string)=> <div className="section-head"><div><h2>{name}</h2><p>{desc}</p></div></div>;
  const pipeline=<div className="pipeline-strip">{STAGES.map((step,i)=><div key={step} className="pipeline-step"><span className="step-icon">{String(i+1).padStart(2,"0")}</span><span>{step}<small>{videos.filter(v=>stageOf(v)===step).length} videos</small></span>{i<7?<ChevronRight size={11}/>:null}</div>)}</div>;
  const panel=(title:string,body:React.ReactNode)=><section className="panel"><div className="panel-heading"><h2>{title}</h2></div>{body}</section>;
  function renderContent(){
    if(page==="dashboard")return <>
      <Head eyebrow="YOUR CREATIVE COMMAND CENTER" title="Make something worth watching." description="From the first spark to the final frame. Your entire studio, in sync." actions={newButton}/>
      <div className="stats-grid">{stats.map((s,i)=><div className="stat-card" key={s.label}><div><span>{s.label}</span>{i===0?<FileText size={16}/>:i===1?<Clapperboard size={16}/>:i===2?<CalendarDays size={16}/>:<BarChart3 size={16}/>}</div><strong>{s.n}</strong><small><i className="tiny-dot violet"/>{s.desc}</small></div>)}</div>
      <div className="dashboard-middle"><section className="spotlight">
        <div className="spotlight-copy"><div className="eyebrow">MACDOTS STUDIO · EARLY ACCESS</div><h2>One workspace. Every creative step.</h2><p>The CreatorOS production experience, prepared for a secure multi-channel cloud release.</p>
        <div className="spotlight-actions"><button className="button light" onClick={()=>navigateTo("studio")}>Open studio <ArrowRight size={15}/></button></div></div>
        <div className="spotlight-visual" aria-hidden="true"><div className="md-spotlight-symbol">••<br/>••</div></div>
      </section>{panel("Up next",<Empty title="No scheduled uploads" description="Only actual verified publishing schedules will appear here." />)}</div>
      {section("One idea. Eight steps.","A clear path from inspiration to publication.")}{pipeline}
      {section("On your creative desk","The latest from your connected channels.")}{videoGrid}
    </>;
    if(page==="studio")return <>
      <Head eyebrow="YOUR PRODUCTION SPACE" title="Production Studio" description="Every video, every stage, from first idea to final review." actions={newButton}/>
      {pipeline}
      <div className="toolbar"><div className="filter-tabs">{["all","draft","script","editing","approval_required","scheduled","published"].map(s=><button key={s} className={`filter-tab ${filter===s?"selected":""}`} onClick={()=>setFilter(s)}>{s==="all"?"All videos":statusNames[s]||s}</button>)}</div></div>
      <div className="md-search-row"><Search size={15}/><input aria-label="Search video projects" placeholder="Search your videos..." value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="Filter channel" value={channel} onChange={e=>setChannel(e.target.value)}><option value="all">All channels</option>{channels.map(c=><option value={c.id} key={c.id}>{c.display_name}</option>)}</select></div>
      {videoGrid}
    </>;
    if(page==="preview")return <><Head eyebrow="VIDEO PLAYER" title="Video Preview" description="Check final footage, captions and audio before exact-file approval."/>{panel("Review workspace",<Empty title="No cloud preview available" description="Local CreatorOS videos and thumbnails remain on your Mac. Secure per-workspace media playback will become available after storage integration." />)}</>;
    if(page==="calendar"){
      const first=new Date(month+"-01T12:00:00");
      const start=(first.getDay()+6)%7;
      const days=new Date(first.getFullYear(),first.getMonth()+1,0).getDate();
      return <><Head eyebrow="YOUR CONTENT CALENDAR" title="Editorial Calendar" description="Plan across channels without confusing ideas with verified publication schedules." />
      <div className="calendar-toolbar"><div className="month-navigation"><button className="icon-button" onClick={()=>setMonth(new Date(first.getFullYear(),first.getMonth()-1,1).toISOString().slice(0,7))}>‹</button><h2>{first.toLocaleDateString("en-IN",{month:"long",year:"numeric"})}</h2><button className="icon-button" onClick={()=>setMonth(new Date(first.getFullYear(),first.getMonth()+1,1).toISOString().slice(0,7))}>›</button></div><span className="md-muted">Verified items only · IST</span></div>
      <div className="md-calendar">{["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].map(d=><div key={d} className="md-dayhead">{d}</div>)}{Array.from({length:start},(_,i)=><div key={"pad"+i} className="md-day faded"/>)}{Array.from({length:days},(_,i)=><div className="md-day" key={i}><b>{i+1}</b></div>)}</div>
      <p className="md-small-note">This calendar is an empty cloud workspace, not a mirror of your existing StayHooked or Sanatan Stories release schedule.</p>
      </>;
    }
    if(page==="library")return <><Head eyebrow="YOUR CREATIVE ARCHIVE" title="Media Library" description="Original footage, licensed photos, audio masters and final edits, separated by workspace." />{panel("Your assets",<Empty title="No assets uploaded" description="Private cloud storage is not configured. Files will require source-rights records and authorized signed uploads." />)}</>;
    if(page==="analytics")return <><Head eyebrow="YOUR CHANNEL PERFORMANCE" title="Analytics" description="Understand your audience using real YouTube analytics, not sample numbers." />{panel("Audience performance",<Empty title="Connect a YouTube channel" description="Views, retention, and subscriber changes will appear after separate Google authorization and channel verification." />)}</>;
    if(page==="publishing")return <><Head eyebrow="FINAL QUALITY GATE" title="Publishing Center" description="Nothing goes live without an approved exact video and validated channel identity." />{panel("Release queue",<Empty title="No verified cloud uploads" description="Publishing is disabled during the private beta. Existing CreatorOS and Metricool schedules are unchanged." />)}</>;
    return <><Head eyebrow="YOUR STUDIO PREFERENCES" title="Settings" description="Connections, workspace configuration and model deployment readiness."/>
      <div className="md-settings-grid">{panel("Identity & workspace",<div className="md-pad"><p>{userEmail?`Authenticated: ${userEmail}`:configured?"No current signed-in creator.":"Dedicated Supabase identity service not connected."}</p><p className="md-muted">This is separate from YouTube publishing authorization.</p>{configured&&!userEmail?<a className="button primary" href="/api/auth/login">Sign in with Google <ArrowRight size={15}/></a>:null}</div>)}
      {panel("Connected channels",<div className="md-pad">{channels.length?channels.map(c=><p key={c.id}><span className="status-dot"/> {c.display_name} · {c.connection_state}</p>):<p>No MacDots channels connected yet.</p>}<p className="md-muted">Personal CreatorOS credentials are not imported.</p></div>)}
      {panel("Cloud production",<div className="md-pad"><div className="md-status"><CloudOff size={18}/> Background rendering not deployed</div><div className="md-status"><Database size={18}/>{ready?"Identity connected":"Dedicated database pending"}</div><div className="md-status"><ShieldCheck size={18}/>Publishing approval gates remain locked</div></div>)}
      {panel("Quality standards",<div className="md-pad"><p>Media-first documentary · evidence-based shots · 1080×1920 output · source rights ledger · reviewed narration and aligned captions · exact-SHA upload approval.</p></div>)}</div>
    </>;
  }
  return <div id="macdots-studio" data-theme={theme}>
    <div className="md-layout">
      <aside className={`sidebar ${mobile?"open":""}`} aria-label="Main navigation">
        <button className="brand" onClick={()=>navigateTo("dashboard")}><span className="brand-symbol md-dots">••<br/>••</span><b>Mac<span>Dots</span></b><span className="version">BETA</span></button>
        <button className="workspace-switch" onClick={()=>navigateTo("settings")}><span className="workspace-avatar">M</span><span><strong>Creator workspace</strong><small>{userEmail?"Your MacDots workspace":"Private cloud beta"}</small></span><ChevronRight size={15}/></button>
        <div className="nav-caption">WORKSPACE</div>
        <nav>{NAV.slice(0,7).map(item=><a href={`#${item.id}`} key={item.id} onClick={()=>setPage(item.id)} className={`nav-link ${page===item.id?"active":""}`} aria-current={page===item.id?"page":undefined}><item.Icon size={16}/><span>{item.name}</span>{item.id==="studio"?<span className="nav-count">{videos.length}</span>:null}</a>)}</nav>
        <div className="sidebar-bottom"><div className="engine-note"><span className="status-dot"/><span>Cloud production engine<small>Not deployed yet</small></span><ShieldCheck size={15}/></div>
          <a href="#settings" className={`nav-link ${page==="settings"?"active":""}`} onClick={()=>setPage("settings")}><Settings size={16}/><span>Settings</span></a>
          <div className="user-block"><span className="user-avatar">M</span><span><strong>Your workspace</strong><small>{userEmail?"Authenticated":"Private · Cloud beta"}</small></span><button className="icon-button" onClick={switchTheme} aria-label="Toggle theme">{theme==="dark"?<Sun size={16}/>:<Moon size={16}/>}</button></div>
        </div>
      </aside>
      <button type="button" className={`nav-backdrop ${mobile?"show":""}`} onClick={()=>setMobile(false)} aria-label="Close navigation"/>
      <div className="main-shell">
        <header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-menu" onClick={()=>setMobile(!mobile)} aria-label="Open navigation"><Menu size={18}/></button><span>Workspace</span><ChevronRight size={13}/><strong>{NAV.find(n=>n.id===page)?.name}</strong></div>
          <div className="topbar-actions"><button className="search-trigger" onClick={()=>navigateTo("studio")}><Search size={15}/><span>Search anything</span><kbd>⌘ K</kbd></button><button className="icon-button" aria-label="Refresh" onClick={()=>window.location.reload()}><RefreshCcw size={17}/></button><button className="icon-button" aria-label="Notifications" onClick={()=>setNotice("No new cloud notifications.")}><Bell size={17}/></button><span className="top-avatar">M</span></div>
        </header>
        <main id="main">{!ready?<div className="notice amber"><LockKeyhole size={16}/><span>{configured?"Sign in to access an isolated creator workspace.":"CreatorOS visual parity preview. MacDots database, OAuth and rendering are intentionally not active."}</span>{configured&&!userEmail?<a href="/api/auth/login">Sign in <ArrowRight size={13}/></a>:null}</div>:null}
          {notice?<div className="notice amber" role="status"><AlertTriangle size={16}/><span>{notice}</span><button className="icon-button" onClick={()=>setNotice("")} aria-label="Dismiss"><X size={15}/></button></div>:null}
          {renderContent()}
        </main>
        <footer className="app-footer"><span><ShieldCheck size={12}/> Private by design. Made for your next great story.</span><span>MacDots <span className="muted">/</span> Cloud beta · Preview</span></footer>
      </div>
    </div>
  </div>;
}
