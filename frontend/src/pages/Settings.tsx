import {useState} from 'react';
import {AlertTriangle, LockKeyhole, Trash2} from 'lucide-react';
import {useNavigate} from 'react-router-dom';
import {useAuth} from '../contexts/Auth';
import {api} from '../services/api';

export default function SettingsPage(){
 const {profile,logout}=useAuth();
 const navigate=useNavigate();
 const [password,setPassword]=useState('');
 const [confirm,setConfirm]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [notice,setNotice]=useState('');
 async function removeAccount(e:React.FormEvent){
  e.preventDefault(); setError(''); setNotice('');
  if(confirm!=='DELETE'){setError('Continue panna confirmation box-la DELETE nu type pannunga.');return}
  setBusy(true);
  try{await api.deleteAccount(password);logout();navigate('/',{replace:true})}
  catch(err){setError((err as Error).message)}finally{setBusy(false)}
 }
 return <div className="page-content settings-page"><div className="page-heading"><div><span className="form-kicker">YOUR ACCOUNT</span><h1>Settings</h1><p>Account details and appearance preferences.</p></div></div><section className="panel settings-card"><div className="settings-card-icon"><LockKeyhole size={19}/></div><div className="settings-card-copy"><h2>Account information</h2><p>{profile?.full_name||'Student'} · {profile?.email||''}</p><small>Student account · {profile?.email?.split('@').pop()||'College email'}</small></div></section><section className="panel settings-card danger-card"><div className="settings-card-icon danger-icon"><Trash2 size={19}/></div><div className="settings-card-copy"><h2>Delete student account</h2><p>This permanently removes your sign-in and personal account details. Your submitted reports stay in campus records, but they will no longer be linked to your account.</p><div className="account-warning"><AlertTriangle size={16}/><span>This cannot be undone. You’ll need to create a new account to sign in again.</span></div><form className="delete-account-form" onSubmit={removeAccount}><label>Current password<input type="password" required minLength={8} autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password"/></label><label>Type <b>DELETE</b> to confirm<input value={confirm} onChange={e=>setConfirm(e.target.value)} placeholder="DELETE" autoComplete="off"/></label>{error&&<div className="form-error">{error}</div>}{notice&&<div className="worker-notice">{notice}</div>}<button className="danger-button" type="submit" disabled={busy}>{busy?'Deleting account…':'Permanently delete account'} <Trash2 size={15}/></button></form></div></section></div>
}
