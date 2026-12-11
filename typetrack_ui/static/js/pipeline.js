// TypeTrack CS-27 - Codex, for Jesse: authorized stored-run visualization.
import {request} from './api.js';
import {$,el,message,report,metrics,show} from './dom.js';
import {count,dateTime} from './format.js';

export async function initPipeline(){
 const button=$('#refresh-pipeline');let version=0;
 async function load(){
  const token=++version;button.disabled=true;
  metrics('#pipeline-metrics',[['Run ID',null,''],['Origin',null,''],['Status',null,'']]);
  $('#pipeline-stages').replaceChildren();message('#pipeline-times','');message('#pipeline-error','');
  message('#pipeline-status','Loading your latest authorized run…');
  try{
   const run=await request('/api/pipeline/runs/latest');if(token!==version)return;
   metrics('#pipeline-metrics',[['Run ID',run.id,'',count],['Origin',run.origin,''],['Status',run.status,'']]);
   message('#pipeline-times',`Started: ${dateTime(run.started_at)} · Finished: ${dateTime(run.finished_at)}`);
   if(run.error_code||run.error_message)message('#pipeline-error',`${show(run.error_code)}: ${show(run.error_message)}`,'error');
   const logs=[...(run.stages??[])].sort((a,b)=>a.ordinal-b.ordinal);
   if(!logs.length)message('#pipeline-stages','No stored stage logs are available for this run.');
   for(const log of logs){
    const row=el('li',null,'stage'),details=el('div');
    details.append(el('strong',String(log.stage??'Unknown stage')),el('p',`Status: ${show(log.status)} · Input: ${count(log.records_in)} · Output: ${count(log.records_out)} · Processing errors: ${count(log.error_count)}`),el('p',log.message??''));
    row.append(el('span',count(log.ordinal),'stage-index'),details,el('span',`${count(log.runtime_ms)} ms`));
    $('#pipeline-stages').append(row);
   }
   message('#pipeline-status',run.status==='failed'?'The last run failed. Review its stored errors and skipped stages.':'Latest authorized run loaded.',run.status==='failed'?'error':'');
  }catch(error){if(token!==version)return;if(error.status===404)message('#pipeline-status','No authorized pipeline run yet. Complete a typing attempt to create one.');else report('#pipeline-status',error);}
  finally{if(token===version)button.disabled=false;}
 }
 button.onclick=load;await load();
}
