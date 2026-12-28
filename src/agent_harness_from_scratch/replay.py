"""第 12 课：把事件嵌入独立 HTML。"""
import json
from pathlib import Path


def export(events, path, *, live=False):
    if not events:
        raise ValueError("没有可回放的事件")
    template = Path(__file__).with_name("replay.html").read_text(encoding="utf-8")
    data = json.dumps({"events": events, "live": live}, ensure_ascii=False)
    # 避免消息中的 </script> 结束数据块。
    Path(path).write_text(template.replace("__DATA__", data.replace("<", "\\u003c")),
                          encoding="utf-8")
