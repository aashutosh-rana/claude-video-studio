# Skit style

**For:** dialogue stories with a recurring cast: comedy skits, problem/solution ads, learning stories, series episodes.

**Cast:** define `"cast"` in the script: `{"asha": {"character": "asha", "voice": "Kore", "style": "bright, curious young woman"}}`.
Create characters with `studio character new <name> --project <slug> --skin ... --hair ... --outfit ...` and check the
preview image. Give each a distinct Gemini voice (Kore, Puck, Charon, Leda, Orus, Aoede, Fenrir, Zephyr...).

**Scenes:** `"visual": {"kind": "dialogue", "set": "living | classroom | office | street | study", "camera": "auto | wide | two | close"}`
and `"lines": [{"who": "asha", "text": "...", "mood": "neutral | shocked | sad | skeptical | smile | thinking | angry", "direction": "whispering", "shot": "close"}]`.
Keep lines short (under 20 words) and natural; 2-3 speakers per scene; at most ~10 lines per scene, then cut to a new
scene or a graphic (motion components work between dialogue scenes, with narration).

**Story shape:** hook line → conflict → turn (someone learns or reveals something) → payoff/punchline → call to action.
Every episode stands alone. Moods carry the comedy: shocked reactions, skeptical looks, angry outbursts.
