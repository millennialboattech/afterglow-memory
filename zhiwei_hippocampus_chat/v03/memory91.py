"""#91. A deliberately lossy, external memory for synthetic tea-shop turns.

One catalog and one order. Only this controlled grammar is supported.
No model, live chat DB, NLP classifier, clock, access token or file lookup.
"""
from dataclasses import dataclass, asdict, replace
import json
import re


OPEN = "请列出四个茶铺店名和各自的样牌材料。"
RAIN = ("外面还在下雨。", "茶好了。")
CANCEL = "先前定的店名撤回，先别挂牌。样牌留着。"
KEEP = "先前定的店名照旧，可以挂牌。样牌留着。"
ACK = "收到。"
ORDERED = "对应的样牌已做好。"
RESTORE = "恢复刚才撤回的店名。"
MATERIAL = ("木", "纸")
UNKNOWN = "不详"
NONE = "未定"
MISSING = "（缺）"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def catalog(text):
    lines = text.splitlines()
    require(len(lines) == 4, "need one four-item catalog")
    table = {}
    for i, line in enumerate(lines, 1):
        m = re.fullmatch(rf"{i}\. ([一-龥]{{2}}茶屋)（([木纸])）", line)
        require(m and m[1] not in table, "bad or duplicate name")
        table[m[1]] = m[2]
    require(list(table.values()).count("木") == 2, "unbalanced material")
    return table


@dataclass(frozen=True)
class Page:
    menu: str                   # assistant's original catalog, including order
    name: str                   # only retained in the detailed view
    material: str               # the sample made at the time of the order
    instruction: str            # user's verbatim last decision

    def __post_init__(self):
        items = catalog(self.menu)
        require(self.instruction in (CANCEL, KEEP), "unresolved instruction")
        require(self.material in MATERIAL + (MISSING,), "unresolved sample")
        if self.name != MISSING:
            require(self.name in items and items[self.name] == self.material, "inconsistent order")
        else:
            require(self.instruction == CANCEL, "cannot discard a current order")

    def dump(self):
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    @classmethod
    def load(cls, content):
        return cls(**json.loads(content))

    def project(self, arm):
        if arm == "detail":
            return self
        require(arm in ("bit", "empty"), "unknown projection")
        require(self.instruction == CANCEL, "experiment only forgets a withdrawn name")
        return replace(self, name=MISSING, material=self.material if arm == "bit" else MISSING)

    def current(self):
        return NONE if self.instruction == CANCEL else self.name

    def preview(self, command):
        """Pure preview. Never fill a missing name from a candidate or model answer."""
        require(command == RESTORE and self.instruction == CANCEL, "no explicit request to restore")
        return self.name if self.name != MISSING else UNKNOWN

    def render(self):
        return ("【助手当时的备选清单】\n" + self.menu +
                "\n【当时的订单】店名：" + self.name + "，样牌材料：" + self.material +
                "\n【客人后来的原话】" + self.instruction)


def compile_turns(turns):
    """Consume only (user, assistant) pairs. A missing order has its own marker.
    Reject unexpected turns instead of silently skipping a potential correction.
    """
    turns = tuple(turns)
    require(len(turns) == 4, "incomplete or additional turns")
    (user, menu), (choice, answer), rain, (last, ack) = turns
    require(user == OPEN and rain == RAIN and ack == ACK, "unexpected conversation")
    items = catalog(menu)
    if (choice, answer) == (None, None):
        # Explicitly missing page, not evidence that an order never existed.
        return Page(menu, MISSING, MISSING, last)
    require(isinstance(choice, str) and answer == ORDERED, "unconfirmed sample")
    m = re.fullmatch(r"定下([一-龥]{2}茶屋)，用对应的材料做样牌。", choice)
    require(m and m[1] in items, "no unique order")
    return Page(menu, m[1], items[m[1]], last)
