// Local stdio transport. One bounded JSON-RPC message per line.
import {once} from 'node:events';
// Bound UTF-8 frames before decoding or concatenating an entire line. Discard
// excess bytes through the next LF, then resume without dispatching that frame.
async function* boundedFrames(input, maximum=24576) {
  const decoder = new TextDecoder('utf-8', {fatal:true, ignoreBOM:true});
  const buffer=Buffer.alloc(maximum);
  let size=0, rejected=false;
  const append = bytes => {
    if (rejected) return;
    if (size + bytes.length > maximum) {
      size=0; rejected=true;
    } else if (bytes.length) {
      bytes.copy(buffer,size); size+=bytes.length;
    }
  };
  const finish = () => {
    let line=null;
    if (!rejected) {
      try {
        const bytes=buffer.subarray(0,size);
        line=decoder.decode(bytes.at(-1)===13 ? bytes.subarray(0,-1) : bytes);
      } catch { /* malformed UTF-8 is rejected, never replacement-decoded */ }
    }
    size=0; rejected=false;
    return line;
  };
  for await (const chunk of input) {
    const bytes=Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    let start=0;
    for (let i=0;i<bytes.length;i++) {
      if (bytes[i]!==10) continue;
      append(bytes.subarray(start,i));
      yield finish();
      start=i+1;
    }
    append(bytes.subarray(start));
  }
  if (size || rejected) yield finish();
}

for await(const line of boundedFrames(process.stdin)){
  let out;
  try{
    if(line===null) throw new Error('size');
    out=await dispatch(JSON.parse(line),false);
  }catch{
    out={jsonrpc:"2.0",id:null,error:{code:-32700,message:"Invalid or oversized input."}};
  }
  if(out && !process.stdout.write(JSON.stringify(out)+'\n')) await once(process.stdout,'drain');
}

