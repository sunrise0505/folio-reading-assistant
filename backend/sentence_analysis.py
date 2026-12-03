"""Explain English dependency parses in Chinese for the reading pane."""

from functools import lru_cache
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from spacy.language import Language
    from spacy.tokens import Token


MAX_SENTENCE_LENGTH = 1600
_PARSE_LOCK = Lock()

SUBJECTS = {"nsubj", "nsubjpass", "csubj", "csubjpass"}
CLAUSE_DEPENDENCIES = {"relcl", "advcl", "ccomp", "xcomp", "csubj", "csubjpass", "acl", "pcomp", "parataxis"}
VERB_POS = {"VERB", "AUX"}
PREDICATE_PARTS = {"aux", "auxpass", "neg", "prt", "cop"}
ROLE_NAMES = {
    "dobj": ("直接宾语", "表示动作直接涉及的对象。"),
    "obj": ("直接宾语", "表示动作直接涉及的对象。"),
    "dative": ("间接宾语", "表示动作的接受者或受益者。"),
    "iobj": ("间接宾语", "表示动作的接受者或受益者。"),
    "attr": ("表语", "说明主语的身份、类别或状态。"),
    "acomp": ("补足语", "补充说明主语或动作涉及的对象的状态。"),
    "oprd": ("宾语补足语", "说明宾语处于什么状态或成为什么。"),
    "expl": ("形式成分", "占据句法位置，具体信息由后面的成分给出。"),
}
MODIFIER_NAMES = {
    "agent": ("被动施事短语", "说明动作由谁或由什么实施"),
    "amod": ("形容词修饰语", "描述中心名词的性质"),
    "appos": ("同位语", "换一种说法说明同一个人或事物"),
    "advmod": ("副词修饰语", "为所修饰的成分补充程度、范围或方式等信息"),
    "npadvmod": ("名词性状语", "补充时间、距离或程度等信息"),
    "prep": ("介词短语", "为所连接的成分补充关系或语境"),
}
ADVERBIALS = {
    "if": ("条件状语从句", "给主句设定条件"),
    "unless": ("条件状语从句", "给主句设定例外条件"),
    "provided": ("条件状语从句", "给主句设定条件"),
    "provided that": ("条件状语从句", "给主句设定条件"),
    "although": ("让步状语从句", "说明即便有这一事实，主句仍成立"),
    "though": ("让步状语从句", "说明即便有这一事实，主句仍成立"),
    "even though": ("让步状语从句", "说明即便有这一事实，主句仍成立"),
    "even if": ("让步条件从句", "提出一个即便成立也不改变主句的假设"),
    "because": ("原因状语从句", "交代主句动作或判断的原因"),
    "when": ("时间状语从句", "说明主句动作发生的时间"),
    "whenever": ("时间状语从句", "说明主句在什么情形或时间反复成立"),
    "once": ("时间状语从句", "说明主句在某事发生后成立"),
    "before": ("时间状语从句", "给主句动作提供一个时间参照"),
    "after": ("时间状语从句", "给主句动作提供一个时间参照"),
    "until": ("时间状语从句", "指出主句动作或状态的时间界限"),
    "where": ("地点状语从句", "说明主句动作发生的地点"),
    "while": ("时间或对比状语从句", "表示同时发生，或突出两个情况的对比，具体含义看上下文"),
    "since": ("时间或原因状语从句", "可交代起始时间，也可给出理由，具体含义看上下文"),
    "so that": ("目的或结果状语从句", "说明动作的目的或结果，具体含义看上下文"),
    "in order that": ("目的状语从句", "说明主句动作的目的"),
    "as if": ("方式状语从句", "通过假设或比拟说明主句动作的样子"),
}
RELATIVES = {"who", "whom", "whose", "which", "that", "where", "when", "why"}
MODAL_MEANINGS = {
    "can": "通常表示能力或可能性",
    "could": "通常表示可能性、过去的能力或较委婉的语气",
    "may": "通常表示可能性或许可",
    "might": "通常表示较不确定的可能性",
    "must": "通常表示义务或较确定的推断",
    "should": "通常表示建议、义务或预期",
    "will": "通常表示将来、意愿或倾向",
    "would": "常用于假设、过去的将来或委婉表达",
}


class SentenceAnalysisUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def english_parser() -> "Language":
    try:
        import en_core_web_sm

        return en_core_web_sm.load(exclude=["ner"])
    except (ImportError, OSError) as error:
        raise SentenceAnalysisUnavailable(
            "长难句解析需要本地英文模型。请按 README 安装长难句解析依赖后重试。"
        ) from error


def quote(text: str) -> str:
    return f"「{text}」"


def fragment(tokens: list["Token"]) -> str:
    """Preserve the source spelling and show gaps when a component is interrupted."""
    ordered = sorted(set(tokens), key=lambda token: token.i)
    if not ordered:
        return ""
    first = last = ordered[0].i
    doc = ordered[0].doc
    parts = []
    for token in ordered[1:]:
        if token.i != last + 1:
            parts.append(doc[first:last + 1].text.strip(" \t\r\n,;:."))
            first = token.i
        last = token.i
    parts.append(doc[first:last + 1].text.strip(" \t\r\n,;:."))
    return " … ".join(part for part in parts if part)


def is_clause(token: "Token") -> bool:
    if token.dep_ in CLAUSE_DEPENDENCIES:
        return token.pos_ in VERB_POS or token.dep_ in {"ccomp", "csubj", "csubjpass", "relcl"}
    return token.dep_ == "conj" and token.pos_ in VERB_POS and token.head.pos_ in VERB_POS


def without_clauses(token: "Token") -> list["Token"]:
    pieces = [token]
    for child in token.children:
        attached_to_clause = child.dep_ == "cc" and any(
            sibling.dep_ == "conj" and is_clause(sibling) and sibling.i > child.i for sibling in token.children
        )
        if not is_clause(child) and not attached_to_clause:
            pieces.extend(without_clauses(child))
    return pieces


def introducer(token: "Token") -> str:
    # Conjunctions such as "so that" may use either a marker or a fixed phrase.
    before = token.doc[token.left_edge.i:token.i]
    leading = " ".join(word.lower_ for word in before[:4])
    for phrase in ("in order that", "even though", "even if", "so that", "as if", "provided that"):
        if leading.startswith(phrase + " ") or leading == phrase:
            return phrase
    for child in token.children:
        if child.dep_ == "mark":
            return child.lower_
        if child.dep_ == "advmod" and child.i < token.i and child.lower_ in ADVERBIALS:
            return child.lower_
    return ""


def clause_description(token: "Token", main: bool) -> tuple[str, str]:
    target = quote(token.head.text)
    marker = introducer(token)
    intro = f"由 {quote(marker)} 引导，" if marker else ""
    if main:
        if token.pos_ not in VERB_POS:
            return "中心成分", f"句法中心是 {quote(token.text)}。这里可能是标题、省略句或短语，主谓结构请结合上文判断。"
        return "主句", f"先找谓语中心 {quote(token.text)}，再看谁或什么与这个谓语发生关系，以及谓语带了哪些补足成分。"
    if token.dep_ in {"relcl", "acl"}:
        if any(child.lower_ == "to" and child.dep_ == "aux" for child in token.children):
            return "不定式后置定语", f"to + 动词放在 {target} 后面，说明它可以用来做什么，或与什么动作有关。"
        relative = next((word.text for word in without_clauses(token)
                         if word.lower_ in RELATIVES and word.dep_ in SUBJECTS | {"dobj", "pobj", "poss", "advmod"}), "")
        opening = f"由 {quote(relative)} 引出，" if relative else ""
        if token.dep_ == "relcl" or relative:
            return "定语从句", f"{opening}修饰先行词 {target}，用一个分句说明它是哪一个或有怎样的特征。"
        return "名词后的修饰结构", f"修饰名词 {target}。可先把这段放到一边，再找名词所在句子的主谓。"
    if token.dep_ == "advcl":
        if marker in ADVERBIALS:
            label, purpose = ADVERBIALS[marker]
            return label, f"{intro}{purpose}，在句法上连接到 {target}。"
        if token.tag_ == "VB" and any(child.lower_ == "to" for child in token.children):
            return "不定式状语", f"以 to + 动词构成，补充 {target} 的目的或结果等信息，具体关系可结合上下文判断。"
        if not marker and token.tag_ in {"VBG", "VBN"}:
            return "分词状语", f"用分词结构修饰 {target}，可补充时间、原因或伴随动作，具体关系可结合上下文判断。"
        return "状语从句", f"{intro}为 {target} 补充动作发生的背景、方式或条件等信息。"
    if token.dep_ == "ccomp":
        if token.head.lemma_ == "be":
            return "表语从句", f"{intro}放在系动词 {target} 后，说明主语的具体内容。"
        if token.pos_ == "ADJ" and not any(child.dep_ in {"aux", "cop"} for child in token.children):
            return "形容词补足结构", f"以 {quote(token.text)} 为中心，补足 {target} 的含义，描述相关对象的状态。"
        if token.head.pos_ in VERB_POS:
            return "宾语或内容从句", f"{intro}补足 {target} 的含义，交代所说、所想或所描述的内容。"
        return "内容从句", f"{intro}交代 {target} 具体涉及的内容。"
    if token.dep_ in {"csubj", "csubjpass"}:
        return "主语从句", f"{intro}整段充当 {target} 的主语，表示被谈论或判断的事情。"
    if token.dep_ == "xcomp":
        explanation = f"作为 {target} 的补足语，表示另一个动作或状态。"
        if not any(child.dep_ in SUBJECTS for child in token.children):
            explanation += "这里没有单独写出主语，通常由上层的主语或宾语提供。"
        return "非谓语补足语", explanation
    if token.dep_ == "conj":
        coordinator = next((child.text for child in (*token.children, *token.head.children)
                            if child.dep_ == "cc" and token.head.i < child.i < token.i), "")
        connection = f"通过 {quote(coordinator)} 与 {target} 并列。" if coordinator else f"与 {target} 并列。"
        shared = "" if any(child.dep_ in SUBJECTS for child in token.children) else "这一部分没有另写主语，通常沿用前一部分的主语。"
        return "并列分句或谓语", connection + shared
    if token.dep_ == "pcomp":
        return "介词的从句补足语", f"说明介词 {target} 后面的内容。"
    return "独立补充分句", f"与 {target} 所在部分并置，补充说明或引出转述内容。"


def item(label: str, text: str, explanation: str) -> dict[str, str]:
    return {"label": label, "text": text, "explanation": explanation}


def clause_parts(token: "Token") -> list[dict[str, str]]:
    children = list(token.children)
    parts = []
    for child in children:
        if child.dep_ in SUBJECTS:
            passive = child.dep_.endswith("pass")
            label = "主语从句" if child.dep_.startswith("csubj") else "主语" if token.pos_ in VERB_POS else "所描述的成分"
            explanation = "承受这个动作。" if passive else "表示谁或什么是这部分话的陈述对象。"
            text = fragment(list(child.subtree) if is_clause(child) else without_clauses(child))
            parts.append(item(label, text, explanation))
        elif child.dep_ == "expl":
            label, explanation = ROLE_NAMES[child.dep_]
            parts.append(item(label, child.text, explanation))

    if token.pos_ in VERB_POS:
        attached = [child for child in children if child.dep_ in PREDICATE_PARTS]
        nonfinite = token.dep_ in {"xcomp", "acl", "relcl", "advcl", "pcomp"} and token.tag_ in {"VB", "VBG", "VBN"} and not any(
            child.tag_ in {"MD", "VBD", "VBP", "VBZ"} for child in attached
        )
        label = "非谓语动词" if nonfinite else "谓语"
        explanation = f"中心动词是 {quote(token.text)}，表达动作、状态或判断。"
        if any(child.dep_ == "auxpass" for child in attached):
            explanation += "助动词和过去分词构成被动语态。"
        if any(child.lemma_ == "have" and child.dep_ == "aux" for child in attached):
            explanation += "have 类助动词与过去分词构成完成结构。"
        if token.tag_ == "VBG" and any(child.lemma_ == "be" for child in attached):
            explanation += "be 和现在分词构成进行结构。"
        modal = next((child for child in attached if child.tag_ == "MD"), None)
        if modal is not None:
            meaning = MODAL_MEANINGS.get(modal.lemma_, "为谓语增加情态意义")
            explanation += f"{quote(modal.text)} 是情态动词，{meaning}。"
        if any(child.dep_ == "neg" for child in attached):
            explanation += "这里包含否定成分。"
        if any(child.lower_ == "to" for child in attached):
            explanation += "to 和动词原形构成不定式。"
        parts.append(item(label, fragment([token, *attached]), explanation))

    for child in children:
        if child.dep_ in ROLE_NAMES and child.dep_ != "expl":
            label, explanation = ROLE_NAMES[child.dep_]
            if child.dep_ == "acomp" and token.lemma_ in {"be", "become", "seem", "remain", "look", "feel", "sound", "appear"}:
                label, explanation = "表语", "放在系动词后，说明主语的性质或状态。"
            parts.append(item(label, fragment(without_clauses(child)), explanation))
        elif child.dep_ in {"ccomp", "xcomp"} and is_clause(child):
            label, explanation = clause_description(child, main=False)
            parts.append(item(label, fragment(without_clauses(child)), explanation))
    return parts


def clause_modifiers(token: "Token") -> list[dict[str, str]]:
    result = []
    nominal_heads = (child for child in token.children if not is_clause(child) and (child.dep_ in SUBJECTS or child.dep_ in ROLE_NAMES))
    for head in [token, *nominal_heads]:
        for child in head.children:
            if child.dep_ in MODIFIER_NAMES:
                if head == token and child.dep_ == "advmod" and (
                    (token.dep_ == "advcl" and child.lower_ == introducer(token))
                    or (token.dep_ in {"relcl", "acl"} and child.lower_ in RELATIVES)
                ):
                    continue
                label, explanation = MODIFIER_NAMES[child.dep_]
                text = fragment(without_clauses(child))
                if text:
                    result.append(item(label, text, f"{explanation}。连接到 {quote(head.text)}。"))
    return result


def clauses_from(token: "Token"):
    yield token
    children = [child for piece in without_clauses(token) for child in piece.children if is_clause(child)]
    for child in sorted(children, key=lambda word: word.left_edge.i):
        yield from clauses_from(child)


def explain_sentence(sentence: str) -> dict:
    with _PARSE_LOCK:
        doc = english_parser()(sentence)
    sentences = [span for span in doc.sents if any(token.is_alpha for token in span)]
    if len(sentences) != 1:
        raise ValueError("请一次选择一个英文句子。")

    main = sentences[0].root
    clauses = []
    for index, token in enumerate(clauses_from(main)):
        label, explanation = clause_description(token, main=index == 0)
        clauses.append({
            **item(label, fragment(without_clauses(token)), explanation),
            "parts": clause_parts(token),
            "modifiers": clause_modifiers(token),
        })
    return {"sentence": sentence, "clauses": clauses}
