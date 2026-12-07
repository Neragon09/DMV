import fs from 'node:fs';
function fitHead(obj,target){
 const v=[],f=[];for(const l of obj.split(/\r?\n/)){let a=l.trim().split(/\s+/);if(a[0]==="v")v.push(a.slice(1,4).map(Number));if(a[0]==="f")f.push(a.slice(1).map(x=>parseInt(x)-1))}
 if(v.length!==4264||f.length!==4238)throw Error("wrong mesh");
 const sub=(a,b)=>a.map((x,j)=>x-b[j]),norm=a=>Math.hypot(...a),dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const r=v.map(a=>[a[0],-a[2],a[1]]),b=[0,1,2].map(j=>[Math.min(...r.map(a=>a[j])),Math.max(...r.map(a=>a[j]))]),scale=(1649.987-1398.843)/(b[2][1]-b[2][0]);
 const base=r.map(a=>a.map((x,j)=>(x-(b[j][0]+b[j][1])/2)*scale+[-.011,-4.489,1524.415][j]));
 const adj=base.map(()=>new Set()),edges=new Map();for(let q of f)for(let j=0;j<q.length;j++){let i=q[j],k=q[(j+1)%q.length];adj[i].add(k);adj[k].add(i);let key=[i,k].sort((a,b)=>a-b).join(",");edges.set(key,(edges.get(key)||0)+1)}
 const boundary=new Set();for(let [k,n] of edges)if(n===1)k.split(",").forEach(i=>boundary.add(+i));
 const near=a=>{let best=Infinity,idx=-1;for(let i=0;i<target.length;i++){let q=target[i],d=(a[0]-q[0])**2+(a[1]-q[1])**2+(a[2]-q[2])**2;if(d<best){best=d;idx=i}}return [Math.sqrt(best),target[idx]]};
 const mean=p=>p.reduce((s,a)=>s+near(a)[0],0)/p.length;
 const fade=base.map((a,i)=>{let x=Math.max(0,Math.min(1,(a[2]-1398.843)/30));return boundary.has(i)?0:x*x*(3-2*x)});
 let out=base.map(a=>a.slice());
 for(let k=0;k<6;k++){
 let d=out.map((a,i)=>{let [dist,q]=near(a);let w=.22*Math.min(1,2.5/Math.max(dist,1e-8))*fade[i];return sub(q,a).map(x=>x*w)});
 for(let k=0;k<3;k++)d=d.map((a,i)=>a.map((x,j)=>.55*x+.45*[...adj[i]].reduce((s,k)=>s+d[k][j],0)/Math.max(1,adj[i].size)));
 out=out.map((a,i)=>{let x=a.map((z,j)=>z+d[i][j]*fade[i]);let diff=sub(x,base[i]),m=Math.min(1,6/Math.max(norm(diff),1e-8));return base[i].map((z,j)=>z+diff[j]*m)});
 }
 const pairs=[...edges.keys()].map(k=>k.split(",").map(Number));const tris=f.flatMap(q=>q.slice(1,-1).map((_,i)=>[q[0],q[i+1],q[i+2]]));
 const normals=(p,q)=>cross(sub(p[q[1]],p[q[0]]),sub(p[q[2]],p[q[0]]));
 const assess=p=>{let ratio=pairs.map(([i,j])=>norm(sub(p[i],p[j]))/Math.max(1e-12,norm(sub(base[i],base[j]))));let deg=0,flip=0;for(let q of tris){let n=normals(p,q),n0=normals(base,q);if(norm(n)<1e-8)deg++;if(dot(n,n0)<=0)flip++}return {edge_ratio_min:Math.min(...ratio),edge_ratio_max:Math.max(...ratio),degenerate_triangles:deg,normal_flips_vs_aligned:flip,mean_nearest_sample_mm:mean(p)}};
 let qa=assess(out),factor=1,before=mean(base);while((qa.edge_ratio_min<.45||qa.edge_ratio_max>2.2||qa.degenerate_triangles||qa.normal_flips_vs_aligned||qa.mean_nearest_sample_mm>before)&&factor>1/128){out=out.map((a,i)=>a.map((x,j)=>(x+base[i][j])/2));factor/=2;qa=assess(out)}
 if(qa.degenerate_triangles||qa.normal_flips_vs_aligned||qa.edge_ratio_min<.45||qa.edge_ratio_max>2.2||qa.mean_nearest_sample_mm>before)throw Error(JSON.stringify(qa));
 let seen=new Set(),components=0;for(let i=0;i<v.length;i++)if(!seen.has(i)){components++;let stack=[i];seen.add(i);while(stack.length){for(let k of adj[stack.pop()])if(!seen.has(k)){seen.add(k);stack.push(k)}}}
 Object.assign(qa,{status:"PRELIMINARY_SAMPLE_FIT_NOT_IDENTITY_VALIDATED",vertices:v.length,quads:f.length,target_sample_points:target.length,mean_nearest_sample_before_mm:before,max_deformation_mm:Math.max(...out.map((a,i)=>norm(sub(a,base[i])))),max_boundary_deformation_mm:Math.max(...[...boundary].map(i=>norm(sub(out[i],base[i])))),boundary_edges:[...edges.values()].filter(n=>n===1).length,nonmanifold_edges:[...edges.values()].filter(n=>n>2).length,components,scale_mm_per_source_unit:scale,accepted_step_factor:factor,body_modified:false,limitations:["Sample of v4.4 target cloud, not direct photograph fitting","No semantic landmark correspondence, collision, self-intersection, neck weld or Blender test","Nearest-sample distance is not identity accuracy"]});
 const write=p=>"# DMV v4.6 head candidate, meters Z up -Y forward; open neck; not integrated\n"+p.map(a=>"v "+a.map(x=>(x/1000).toFixed(9)).join(" ")).join("\n")+"\n"+f.map(q=>"f "+q.map(x=>x+1).join(" ")).join("\n")+"\n";
 return {qa,aligned:write(base),candidate:write(out)};
}
const r=fitHead(fs.readFileSync('v4.6/source/makehuman_head_raw.obj','utf8'),JSON.parse(fs.readFileSync('v4.6/source/target_sample_mm.json','utf8')).points); fs.mkdirSync('v4.6/mesh',{recursive:true});fs.mkdirSync('v4.6/qa',{recursive:true});fs.writeFileSync('v4.6/mesh/DMV_Head_aligned.obj',r.aligned);fs.writeFileSync('v4.6/mesh/DMV_Head_candidate.obj',r.candidate);fs.writeFileSync('v4.6/qa/fit_report.json',JSON.stringify(r.qa,null,2));console.log(r.qa);
