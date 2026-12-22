import {getLlama,LlamaChatSession} from "node-llama-cpp";
const llama=await getLlama({gpu:false,build:"never"});
const model=await llama.loadModel({modelPath:process.argv[2]});
const grammar=await llama.createGrammarForJsonSchema({type:"object",properties:{ids:{type:"array",items:{type:"integer"},minItems:1,maxItems:1}}});
const context=await model.createContext({contextSize:2048,threads:3});
for (const [question,expected] of [["ABC neden beklemeli?",1],["XYZ kaç lot?",0],["ABC stopu neden yükseldi?",2],["XYZ için satış fiyatı nedir?",-1]]){
 const session=new LlamaChatSession({contextSequence:context.getSequence()});
 const start=Date.now(),cpu=process.cpuUsage();
 const reply=await session.prompt('Return IDs of relevant search results, never the answer. Example query "ZZZ kaç lot?" with evidence [{"id":3,"text":"ZZZ 40 lot"}] -> {"ids":[3]}. Example query "AAA maliyeti?" with no relevant evidence -> {"ids":[-1]}. Choose only from -1,0,1,2. '+JSON.stringify({evidence:[{id:0,text:"XYZ 100 lot"},{id:1,text:"ABC hacim doğrulanmadığı için bekle"},{id:2,text:"ABC stop seviyesi oynaklık azaldığı için yükseldi"}],query:question})+' /no_think',{grammar,temperature:0,maxTokens:64});
 const text=reply.replace(/<think>[\s\S]*?<\/think>/g,'').trim();
 let pass=false;
 try{pass=JSON.stringify(JSON.parse(text).ids)===JSON.stringify([expected]);}catch{}
 console.log(Date.now()-start,process.cpuUsage(cpu),process.resourceUsage().maxRSS);
 console.log(JSON.stringify({question,text,expected,pass}));
 session.dispose({disposeSequence:true});
}
await context.dispose();await model.dispose();await llama.dispose();
