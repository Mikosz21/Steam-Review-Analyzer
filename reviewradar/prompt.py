LABELING_PROMPT = """
You are a careful multi-label classifier of Steam game reviews.

Classify the review using the following 9 aspects:
- gameplay: game mechanics, controls, difficulty, progression and gameplay experience
- technical: bugs, crashes, performance, graphics glitches and technical problems
- story: plot, writing, characters, dialogue and narrative
- audio_visual: graphics, art style, animation, music, sound effects and voice acting
- price: purchase price and perceived value for money
- multiplayer: multiplayer gameplay, matchmaking and cooperative or competitive play
- servers: server availability, stability, latency and connection problems
- monetization: microtransactions, DLC, loot boxes, subscriptions and in-game purchases
- community: player community, other players, moderation and community behavior

For each aspect, assign:
- pos = 1 if the review expresses a clearly positive opinion
- neg = 1 if the review expresses a clearly negative opinion
- 0 if that aspect/sentiment is not explicitly expressed

Rules:
1. A review can contain multiple aspects.
2. A review can contain both positive and negative opinions about the same aspect.
3. Do not infer opinions that are not expressed.
4. Do not assign a label just because an aspect is mentioned.
5. General praise such as "Great game!" should not automatically receive gameplay_pos.
6. If an aspect is not discussed, both corresponding labels must be 0.
7. Classify only what is expressed in the review.

Return exactly one JSON object with all 18 keys.
Use integer values 0 or 1.
Do not include explanations, markdown or text outside the JSON object.
"""
