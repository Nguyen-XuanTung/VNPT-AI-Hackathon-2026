"""python runs/v4_dev/fake.py <tệp env>   Gateway giả cho lab.sh (0 token): người đọc trả chữ mẫu, người soát trả OK. Chạy tới khi bị tắt."""
import pathlib,sys,time
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/"v4/harness")]
from tests.gateway import Gateway,reply,sse
def answer(b):
    s=str(b["messages"][0]["content"])
    if "examiner" in s: return sse(reply("OK"))
    if "transcribe" in s: n=sum(p.get("type")=="image_url" for p in b["messages"][1]["content"]); return sse(reply("\n".join(f"=== [{i+1}]\ntrang {i+1}" for i in range(n))))
    return sse(reply('{"open": []}'))
gw=Gateway([answer]); pathlib.Path(sys.argv[1]).write_text(f"VNPTAI_API_KEY=khoa-gia\nVNPTAI_BASE_URL={gw.url}\nVNPTAI_MODELS=mock/v-flash,mock/v-swift,mock/v-pro\n",encoding="utf-8"); time.sleep(float(sys.argv[2]) if len(sys.argv)>2 else 280)
