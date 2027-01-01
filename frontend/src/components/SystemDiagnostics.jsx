import {useEffect,useState} from 'react'
import {supabase} from '../lib/supabase'

export default function SystemDiagnostics({user,role}){
 const [db,setDb]=useState('Checking...')
 const [errorType,setErrorType]=useState('')
 useEffect(()=>{
  let active=true
  async function check(){
   try{
    const {error}=await supabase.from('profiles').select('id').limit(1)
    if(error)throw error
    if(active)setDb('Operational')
   }catch(e){
    if(active){setDb('Check required');setErrorType(e?.name||'Connection error')}
   }
  }
  check()
  return()=>{active=false}
 },[])
 const isAdmin=['admin','super_admin','super_user'].includes(String(role||'').toLowerCase())
 return <section className="admin-studio"><h2>System Diagnostics</h2><p>Monitor the basic health and configuration of EcoLoop Node.</p>{!isAdmin?<p>Administrator permissions are required.</p>:<><h3>🔧 System Status</h3><div className="admin-metrics"><article><small>Application</small><strong>EcoLoop Node</strong></article><article><small>Application Version</small><strong>2.0</strong></article><article><small>Database Connection</small><strong>{db}</strong></article></div>{errorType&&<p>Error type: {errorType}</p>}<hr/><h3>👤 Session Status</h3><p>Login status: {user?.id?'Logged in':'Logged out'}</p><p>Administrator access: Yes</p><hr/><h3>⚙️ Application Configuration</h3><p>Application name: EcoLoop Node</p><p>Version: 2.0</p><p>Database provider: Supabase</p><p>Interface framework: React</p><p>This page performs basic connection checks only. It does not expose credentials, authentication tokens or private database information.</p><small>For technical errors, check the application and Supabase project logs.</small></>}</section>
}
