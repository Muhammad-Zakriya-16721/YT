title: Ask a chat AI and paste its answer
1 Copy the brief. It contains the look, the rules of the tool, the numbered beats and the exact JSON the AI must answer with. Long videos come in parts (5, 10 or 15 beats each), because chat AIs cut long answers. Choose Image, Video or both, and Missing beats, All beats or a list like 3, 5-8.

2 Paste the answer and press Test paste (Ctrl Enter). Text and code fences around the JSON are ignored. The answer is {"prompts":[{"beat":3,"tool":"image","prompt":"..."}]} or just the array. A beat can be skipped with {"beat":4,"tool":"image","skip":true,"reason":"..."}. Each prompt is 10 to 4000 characters. The test stores nothing.

3 Apply. Every entry gets one row: New, Replaces yours (choose Keep or Replace per beat), Skipped or Error. If any entry has an error nothing is applied, unless you choose Apply the valid ones. One Undo reverts a whole apply. Pasting the next part adds to what is already applied.

Warnings: a word of the look's avoid list inside a prompt, the same prompt on two beats, or a different look name in the answer.
