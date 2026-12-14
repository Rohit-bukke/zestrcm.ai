// Seeded synthetic RCM data, Jan–Jun 2026. Same seed => same data on every refresh.
export const END='2026-06-30';
export const ORGS=['Growth Orthopedics','Advanced Medical Group','Premier Specialty Care'];
export const PAYERS=['Medicare','Medicaid','UnitedHealthcare','Aetna','Cigna','Blue Cross Blue Shield','Humana','Tricare','Self Pay','Other Commercial'];
const RATE=[.38,.3,.55,.52,.54,.5,.45,.4,.7,.5];
export const LOCATIONS=['Northside Clinic','Downtown Surgery Center','Westfield Office','Lakeview Clinic','Riverside Center','Eastgate Office'];
export const DENIAL_REASONS:[string,string][]=[['Eligibility','CO-27'],['Authorization','CO-197'],['Medical Necessity','CO-50'],['Coding Errors','CO-16'],['Duplicate Claims','CO-18'],['Timely Filing','CO-29'],['Coordination of Benefits','CO-22'],['Missing Information','CO-252'],['Other','CO-45']];
const CPT=['99213','99214','99203','27447','29881','20610','73721','97110','64483','99204','27130','23412'];
const ICD=['M17.11','M25.561','S83.211A','M54.5','M75.100','M16.11','G56.00','M51.26'];
const FN=['James','Mary','Robert','Patricia','John','Jennifer','Michael','Linda','David','Elizabeth','Carlos','Priya','Wei','Aisha','Daniel'];
const LN=['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis','Martinez','Patel','Nguyen','Lee','Walker','Hall','Young'];
function rng(a:number){return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const r=rng(20260630);const pick=<T,>(a:T[])=>a[Math.floor(r()*a.length)];const rr=(a:number,b:number)=>a+r()*(b-a);
export type Claim={claimNumber:string;patientId:string;patient:string;org:string;payer:string;provider:string;location:string;cpt:string;icd:string;serviceDate:string;claimDate:string;billed:number;paid:number;patientPaid:number;contractual:number;writeoff:number;status:'Paid'|'Denied'|'Pending'|'Rejected';denied:boolean;firstPass:boolean;denial?:{code:string;reason:string;date:string;amount:number;recovered:number}};
export const PROVIDERS=Array.from({length:20},(_,i)=>({name:`Dr. ${FN[(i*7)%FN.length][0]}. ${LN[i%LN.length]} (${i+1})`,org:ORGS[i%3]}));
const PATIENTS=Array.from({length:1000},(_,i)=>({id:`PT${100000+i}`,name:`${pick(FN)} ${pick(LN)}`}));
const day=(d:number)=>new Date(Date.UTC(2026,0,1)+d*864e5).toISOString().slice(0,10);
export const CLAIMS:Claim[]=Array.from({length:5000},(_,i)=>{
 const sd=Math.floor(r()*180),cd=Math.min(sd+1+Math.floor(r()*4),180),ageDays=180-cd;
 const pi=Math.floor(r()*PAYERS.length),prov=pick(PROVIDERS),pt=pick(PATIENTS);const oi=ORGS.indexOf(prov.org);
 const billed=Math.round(rr(150,4500)),allowed=billed*RATE[pi];const x=r();const pendingP=ageDays<30?.5:.07;
 const status:Claim['status']=x<.03?'Rejected':x<.03+pendingP?'Pending':x<.18+pendingP?'Denied':'Paid';
 let paid=0,patientPaid=0,contractual=0,writeoff=0,denial:Claim['denial'];
 if(status==='Paid'){patientPaid=allowed*.1*rr(.4,1);paid=allowed*.9*rr(.97,1);contractual=billed-allowed;writeoff=r()<.12?(allowed-paid-patientPaid)*.5:0}
 if(status==='Denied'){const [reason,code]=pick(DENIAL_REASONS);const rec=r()<.35?allowed*.9*rr(.8,1):0;paid=rec;contractual=rec?billed-allowed:0;denial={code,reason,date:day(cd+7),amount:billed,recovered:rec}}
 return{claimNumber:`CLM-${2026000+i}`,patientId:pt.id,patient:pt.name,org:ORGS[oi],payer:PAYERS[pi],provider:prov.name,location:LOCATIONS[oi*2+(r()<.5?0:1)],cpt:pick(CPT),icd:pick(ICD),serviceDate:day(sd),claimDate:day(cd),billed,paid,patientPaid,contractual,writeoff,status,denied:status==='Denied',firstPass:status==='Paid'||status==='Pending',denial};
});
