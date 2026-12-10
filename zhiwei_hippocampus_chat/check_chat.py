"""Offline regression of the chat/storage path. The stand-in supplies literal replies."""
from contextlib import closing
import json
from pathlib import Path
import tempfile

from chat import exchange, open_memory


class ScriptedReader:
    input_budget = 8000

    def __init__(self, reply):
        self.reply = reply
        self.seen = ""

    def encode(self, text):
        return text

    def answer(self, prompt):
        self.seen = prompt
        return self.reply


def main():
    with tempfile.TemporaryDirectory() as tmp:
        bank = Path(tmp) / "chat.sqlite3"
        reader = ScriptedReader("我提议给小船取名白鹭。")
        with closing(open_memory(bank)) as db:
            first, _, used = exchange(db, "day1", "给小船取个名字吧。", reader)
            assert used == []
            reader.reply = "好，那就叫青苇。"
            second, _, used = exchange(db, "day1", "改一下，叫青苇。", reader)
            assert used == [first] and "白鹭" in reader.seen
        with closing(open_memory(bank)) as db:
            reader.reply = "这只是第三轮替身的输出。"
            third, _, used = exchange(db, "day2", "小船最后叫什么？", reader)
            assert used == [first, second]
            assert reader.seen.index("白鹭") < reader.seen.index("青苇")
            assert '"assistant": "我提议给小船取名白鹭。"' in reader.seen
            row = db.execute("SELECT * FROM turns WHERE id=?", (third,)).fetchone()
            assert row["assistant_text"] == reader.reply and json.loads(row["used_ids"]) == used
            _, _, used = exchange(db, "day3", "volcanology", reader)
            assert used == [] and "白鹭" not in reader.seen
            reader.reply = ""
            try:
                exchange(db, "day3", "没完成的回合", reader)
            except ValueError:
                pass
            else:
                raise AssertionError("empty assistant reply was committed")
            assert db.execute("SELECT count(*) FROM turns").fetchone()[0] == 4
        with closing(open_memory(Path(tmp) / "blank.sqlite3")) as db:
            reader.reply = "空库测例。"
            _, _, used = exchange(db, "new", "小船最后叫什么？", reader)
            assert used == [] and "青苇" not in reader.seen
    print("OK: live-turn path with scripted replies, reopen, source labels, correction, unrelated query, empty reply, blank bank.")


if __name__ == "__main__":
    main()
