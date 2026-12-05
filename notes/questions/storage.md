# Questions, session 19 Storage (AskUserQuestion IS in my tool list, but the user is asleep: MAIN answers, labelled MAIN-decided). Built so every choice below is one constant/flag.
Q1 (destructive, needs USER). Soft delete of a video: what happens to the Drive folder?
 A (my build, safest): local folder moves to `<root>/.trash/`, Drive folder is NOT touched, marked deleted by `manifest.json` ("deleted_at"). After 30 days the item says "ready to purge"; the app never deletes anything on Drive by itself. "Delete forever" (typed confirmation) removes local trash only; removing the Drive folder stays a manual action in Drive.
 B: also remove the Drive folder on final purge (irreversible; Drive Trash keeps it 30 days only if done through Drive UI, UNVERIFIED for mount deletes).
 Recommendation: A. Building A now.
Q2. Title rename: NOT built (needs folder name + manifest + Drive path design). OK?
Q3. Startup cell: restore nothing at start except the LAST-OPENED video (cheap). Recorded in `<root>/last_opened.json`. OK?
Q4. Archive "all finished videos": "finished" = steps.py done_n == built steps (Home 'Done' rule). OK?
Q5. Idle dialog default policy for videos/models: "Ask" (card). Auto never default. OK?
