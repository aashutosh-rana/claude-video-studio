---
name: ad
description: Short performance ad (15-30 s) for Meta/YouTube/TikTok with hook variants for A/B testing. Builds 3 versions of the same ad with different hooks. E.g. "/ad my coffee app, pain and speed angles".
---

1. Run `/hooks` for the product to get 6-10 hook lines across angles; pick the 3 strongest different angles.
2. Run the `/product` workflow once, then copy the project 3 times (`projects/<slug>-a`, `-b`, `-c`) changing only the hook
   scene(s), so the rest renders from cache-equivalent content.
3. Build all three, run the quality pass on each, and deliver them side by side with the hook text for each.
Keep claims verifiable; end every version with the same clear call to action.
