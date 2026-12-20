// Local stdio transport. One bounded JSON-RPC message per line.
import {once} from 'node:events';
import {createInterface} from 'node:readline';
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
  let out;
  try{
    if(Buffer.byteLength(line)>24576) throw new Error('size');
    out=await dispatch(JSON.parse(line),false);
  }catch{
    out={jsonrpc:"2.0",id:null,error:{code:-32700,message:"Invalid or oversized input."}};
  }
  if(out && !process.stdout.write(JSON.stringify(out)+'\n')) await once(process.stdout,'drain');
}

