"""Per-account automation rules. Pure logic, no Telegram calls."""
import random

SHAYARI = ["Lafz kam hain par ehsaas gehra hai,\nTeri yaadon pe mere dil ka pehra hai.",
           "Chai ki pyali aur shaam ka nazara,\nDost saath ho to har pal hai pyara.",
           "Raaste mushkil hain to kya hua,\nHausla saath ho to safar bhi dua.",
           "Muskurahat teri subah si lagti hai,\nBaatein teri dil ko dawa si lagti hain."]
DAILY_CAP, AFK_GAP, REACT_GAP = 10, 3600, 30


def new_state():
    return {"rules": {}, "replies": {}, "react": {}, "custom": [], "afk": None,
            "paused": False, "cooldown": 1800}


def command(s, name, arg, chat, target, now):
    """target is (sender_id, display_name) of the replied-to message, or None."""
    word, _, rest = arg.partition(" ")
    if name == "shayari":
        if word == "list":
            return "\n".join(f"{r['name']} in chat {k.split(':')[0]}" for k, r in s["rules"].items()) or "No active rules."
        if word in ("pause", "resume"):
            s["paused"] = word == "pause"
            return f"Shayari {word}d."
        if word in ("random", "test"):
            return random.choice(SHAYARI + s["custom"])
        if word == "add" and rest and not rest.startswith("."):
            s["custom"].append(rest[:500])
            return "Shayari added."
        if word == "cooldown" and rest.isdigit() and 1 <= int(rest) <= 1440:
            s["cooldown"] = int(rest) * 60
            return f"Cooldown: {rest} minutes."
        if word in ("", "off"):
            if not target:
                return "Reply to a person's message with .shayari or .shayari off. See .shayari list"
            key = f"{chat}:{target[0]}"
            if word == "off":
                return "Disabled." if s["rules"].pop(key, None) else "No rule for this person here."
            s["rules"][key] = {"name": target[1], "last": 0, "day": 0, "count": 0}
            return f"Shayari enabled for {target[1]} in this chat only. Stop: reply with .shayari off"
        return "Usage: .shayari [off|list|pause|resume|random|add TEXT|cooldown MINUTES]"
    if name == "afk":
        s["afk"] = {"reason": arg[:200], "since": now, "seen": {}}
        return "AFK enabled."
    if name == "back":
        s["afk"] = None
        return "Welcome back. AFK disabled."
    if name == "autoreply":
        rules = s["replies"].setdefault(str(chat), {})
        if word == "add" and "|" in rest:
            key, reply = (p.strip() for p in rest.split("|", 1))
            if key and reply and not reply.startswith("."):
                rules[key.casefold()] = {"text": reply[:1000], "last": 0}
                return "Auto reply added for this chat."
        if word == "remove":
            return "Removed." if rules.pop(rest.strip().casefold(), None) else "Not found."
        if word == "list":
            return "\n".join(f"{k} → {v['text']}" for k, v in rules.items()) or "No auto replies here."
        return "Usage: .autoreply add word | reply, .autoreply remove word, .autoreply list"
    if name == "react":
        if arg == "off":
            s["react"].pop(str(chat), None)
            return "Auto react off."
        if not arg:
            return "Usage: .react ❤ or .react off"
        s["react"][str(chat)] = {"emoji": arg, "last": 0}
        return f"Auto react {arg} enabled in this chat."
    if name == "stop":
        s.update(rules={}, replies={}, react={}, afk=None)
        return "All automations stopped."


def incoming(s, chat, sender, text, private, mentioned, now):
    """Returns (reply or None, emoji or None). Claims cooldowns before anything is sent."""
    reply = emoji = None
    react = s["react"].get(str(chat))
    if react and now - react["last"] >= REACT_GAP:
        react["last"], emoji = now, react["emoji"]
    afk = s["afk"]
    if afk and (private or mentioned) and now - afk["seen"].get(str(sender), 0) >= AFK_GAP:
        afk["seen"][str(sender)] = now
        mins = int((now - afk["since"]) // 60)
        return f"I'm away ({mins} min). {afk['reason']}".strip(), emoji
    auto = s["replies"].get(str(chat), {}).get(text.strip().casefold())
    if auto and now - auto["last"] >= s["cooldown"]:
        auto["last"] = now
        return auto["text"], emoji
    rule = s["rules"].get(f"{chat}:{sender}")
    if rule and not s["paused"] and now - rule["last"] >= s["cooldown"]:
        day = int(now // 86400)
        if rule["day"] != day:
            rule.update(day=day, count=0)
        if rule["count"] < DAILY_CAP:
            rule.update(last=now, count=rule["count"] + 1)
            reply = random.choice(SHAYARI + s["custom"])
    return reply, emoji
