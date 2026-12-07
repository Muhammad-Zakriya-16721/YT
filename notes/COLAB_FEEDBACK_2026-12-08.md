# USER real-Colab test feedback (build 9219668 = sessions 1-10; sessions 11/20 NOT in it), recorded verbatim by MAIN 2026-12-08
Source: the USER's chat message after the first real Colab run (Voice Studio on Colab, share link). Images: `notes/colab_feedback/img01.png` ... `img17.png`, in the order the USER attached them (the USER refers to them as "Img N"). MAIN's one-line reading of each image is UNVERIFIED (labelled "MAIN reads").
Status of every item: NOT FIXED, NOT YET INVESTIGATED (a read-only review session is asked to investigate; fixes come in a later build session).
NOTE: build 9219668 does NOT contain session 20's changes (toasts, Starting look, Colab cell, etc.): some items may already be fixed on main; the review must say so per item.

## Images (MAIN reads, UNVERIFIED)
img01 = "Loading..." splash with a small isometric brown loader. img02 = row menu "OPEN AT STEP" with a red box on an empty (i) bar, "Open video home / Archive video (On Drive only) / Duplicate as blank script (Open it first) / Delete (Kept 30 days)". img03 = Settings > AI models table with number spinner inputs (min 10/20 with up/down arrows), Manual/Ask/Auto, Unload now. img04 = header gear popover: Motion, Editor text size, Density (Compact selected), Listen-through speed (1x selected, red box), Quiet mode, Soft chime. img05 = Voice page with many red boxes (paragraph filters, waveform, buttons, "Stopped at paragraph 2: it has no audio", Heard back, Takes, bottom-right orange Next button with NO visible label, only "Alt →"). img06 = New voice drawer (Import a clip drop zone, checks "Level good peak 0.68", "Background quiet 53 dB between speech and background"). img07 = Voices page: row menu open, right panel Samples/Words in the sample ("Hi"), Make test sentence, Compare with. img08 = Voice paragraph list with filter Stale (0) selected: "No paragraph matches this filter". img09 = Voice waveform + Take 1 with Play red-boxed. img10 = Takes list (Take 4 current, Take 3, Take 2) red box. img11 = Look page with many red boxes (saved looks, Test on beat 3, three preview thumbnails, form, right "Test prompt for beat 3"). img12 = Look "Let an AI write the look" (Copy AI instructions, paste box, Check and fill fields, Save as new look, "Not saved yet"). img13 = Look chosen ("Done Look chosen: Engineering Blueprint"), bottom-right orange Next button with NO visible label. img14 = Scenes (beat 1 diagram, red boxes on beat list, tools, right prompt panel, bottom-right unlabeled button). img15 = Scenes beat 2 with a dropped Gemini image, tag AI-made, picture type AI stylised. img16 = Render step still the OLD Gradio tab ("ERROR: cannot render: no scene plan yet: paste one, or ask an AI using the scene_plan instructions"). img17 = Home (Continue: Render, rows, "Open video home" button while already on Home).

## USER text (verbatim; typos kept)
"notedown these things, we have to fix these:

* The loading animation --> img attached 1
* this red box fixing --> Img attached 2
* If we are already at home, then how can u say Open Video home?  --> Img attached 2
* arroes up/down, almost everywhere same problem --> img 3
* compacted, and since we have opened, it should show/highlight/bg color change that this is opened, not simple, almost all palces (all mean all, everywhere same problem, if something is opened/stuff (think carefully), it should show/highlight/bg color change that this is opened) have same problem --> Img 4
* In search, hovereffect when hovering over stuff and increase the overall width/size/height of search, its too compacted/little
* when I opened Connection toast/page, in front of GPU, it said not reported by this build. So think carefully, no placeholder and stuff, real data/stuff in all places, so think carefully
* There is Channel name andd numbring, what does numbring mean? where is its i icon?
* When writing script, if we shift enter, it should split the parah on that point, for enter, only next line, but same parah. and let the 2 line space to start new line stay
* There is another problem, after I staid idel for 5-10 mins, it askedd to un-load models, I did for all, but that also stoped the colab server, so from now on, a little model any should always be loadded no mater what. and it shouldn't be allowed to unload
* Server stopedd toasts/loading/box/tab all came/working, so they are good.
* But on the server retry: open Colab button, it opened colab website, not the notebookk where I was workking, so if there is a way for that, then do so
* On buttons, it says that server is not reachable, and they are not clickable, which is good
* the reconnection system, everytime colab restarts, it generates a new linkk, so it doesn't mater if we clickk reconnect if colab server restarts overall
* In the last attempt/old window, I was making Demo 3, which after canceling and opening newer one, didn't show/load. yes if URL is same, I know it would/can save, so that's not new but is good

------------_
Page Voice:

* several problems
* the play/pause button didn't change
* The play bar animations where not smooth, immersive particlles, and stuff
* The audio generating animations, there were none, it was like I clickked generate audio and it started, then didn't know how much is dodne, then after some time, it said done. No progress bar and stuff which I previously said too, is important
* I've highlightedd the areas which could have and also have problems, so fix them --> img 5
* When I was importing a voice sample, and clicked somewhere, the voice addition sidebar got hidden, and I couldn't find it again
* is the ddb valuse correct which shows after a voice is uplaoded/checkked?
* Problems: --> img 6 attached. U can see the problems
* I was able to write only a later Hi in place of Word sample when uploading new voice, which is totaly wrong, that auddio was 26 sec long, and I didn't said that.
* So we can do it like, let wisper transcribe it, like a button which if I press, will transcribe it, and it will show the text in the input, we can accept it or remove it or edit it or recheck/re-transcribe it. That would be easier and better.
* problems: img attached 7
* No button/going backk option in top left corner, likke I opened this voice page from the Audio step of video, so there should be option to go back to that step.
* Deleted voice is in _trash folder of drive
* When I clickk play of the take which is in bottom, it doesn't show/play the upper main one --> Img 9 attached
* problems u can see already --> img 10 attached. regenerating generate different pace voices, but overall voice is same. I was not able to scroll even when Take 1 is out of screen, so only correct part scroll pls. ANd I thinkk it removed Take 1 after that. its like 3 takes saving at a time, which is wrong, save the ones which I want to save, like a button which will save those takes and they won't get auto delete only after I remove them myself
* I clicked that button (bottom right, which was suppose to be of Look step), it didn't do anything, like didn't took me to next step. both voices were generated and I selected the ones which I like, but still same. In frustration I clicked/pressed Ctrl + Enter, but it regenerated Beat 1, even though I was on Beat 2 page, and that should have took me to next page. So I went myself manually

==========+

Look Page

* I copied instructions, gave to gemini, it gave json, I pasted, and it generated
* but what to do next? i tried clicking all places, but all are not workking.
* like: Tried clicking those 3 diagrams, they didn't do anything. There are lots of ddesign/animations/click problems too, like copy animations/click animations, a but up and down and stuff like that. Img attachedd 11 and 12
* Until I clicked save this look, it didn't let me through
* Other things seems to be working correctly, but u can check still
* same button problem again --> img 13
* There are some other problems too

==========+

Scenes Page:

* It has slots of problems too, some little and some big, I've attached images

==================+

hmm, I will think of a way to connect u to Colab, so u can run these tests yourself, andd write proper i icons, notes/docs, prompts/skills, automation scripts, and lots of stuff, so it will be really easy to make video. So think carefully and deeply.

========

I've found a way to connect u to Colab MCP, did check on another session and it said it was working, so lets see if u can work too or not.
So, save all thse things, revord all problems, run a sub-session which will research/thorough review all those problems/stuff, and write ddetailed/good report/stuff"

## MAIN notes (UNVERIFIED, for the review to check)
- "same button problem" (img05/13/14, also Look/Scenes): the primary bottom-right Next button shows no label in the screenshots (only "Alt →"); it did nothing when clicked in Voice. Ctrl+Enter ran Make clip for beat 1 while beat 2 was shown (key meant "Next" per spec?).
- Idle unload: "Unload all" via the idle prompt reportedly stopped the Colab server (the app became unreachable). Cause unknown. USER rule from now: a small model must always stay loaded and must not be unloadable.
- Sample transcript: the New-voice drawer accepted only the word "Hi" for a 26 s clip. USER idea: a Whisper "Transcribe" button that fills the box; accept / edit / remove / re-transcribe.
- Colab MCP: MAIN's tool list does NOT show a Colab tool (ToolSearch "colab" found none), so MAIN cannot reach Colab yet.
