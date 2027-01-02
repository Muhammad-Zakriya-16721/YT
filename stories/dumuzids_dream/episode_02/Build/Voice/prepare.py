import csv,hashlib,zipfile
from pathlib import Path as P
v=P('../../../../Videos/Series 01/Ep 02')
shared=P('../../Ep 01 - Inana/Voice')
p=['']+(v/'story-draft.txt').read_text().strip().split('\n\n')
assert len(p)==182
def change(i,s):p[i]=s
change(4,'They each make him a promise. If they give him away, they’ll let his own black sheepdog tear them apart.')
change(6,'And here’s the strange thing. You’ll hear that person insist, again and again, that they have no idea where he is.')
change(13,'He’s asking the whole world to mourn him. And so far, there isn’t a hunter in sight.')
change(32,'Her name is Geshtinanna. He calls for the woman who knows how to write on clay. Bring me my sister. He calls for the musician who knows the songs. Bring me my sister. And then, the reason he needs her. She knows how to read a dream.')
change(36,'We’ve crossed from his side of the conversation to hers.')
change(45,'For the first time in this dream, she has to say the word, us.')
change(53,'There they are. The very cuffs she saw in his future, on their way to him now.')
change(61,'There are places out here where a man could disappear. Dumuzid names them for his sister. The short grass, if he gets down low enough. The taller growth beyond it. And a place called Arali, where he could hide among the banks of earth.')
change(66,'The clay is damaged just where we’d most like an introduction. What has this man done to earn that kind of trust?')
change(104,'And of all the things he could think about now, he imagines a child being carried down a street.')
change(114,'Dumuzid is married to Inana. In a different Sumerian poem, she gets to leave the land of the dead by handing her husband over in her place.')
change(115,'In the story we’re telling today, that same marriage gives him a chance to escape.')
change(119,'Think about those cuffs.')
change(120,'The hunters have made them to fit a man. Dumuzid asks Utu to give him the hands and feet of a gazelle, so he can run for his life.')
change(126,'How they know to look there, the poem never tells us.')
change(140,'Then Belili steps outside.')
change(147,'Hide on the plain, and a friend can name the place. Hide inside a house, and the woman who takes you in can give you away without saying a word.')
change(155,'And there’s something we know about his sister, too.')
change(156,'She’s already seen how this ends.')
change(168,'In one surviving version of the poem, the hunters enter the enclosure one by one. And as each of them goes in, a little more of the shepherd’s dream comes true.')
change(173,'All that fear in a dream where somebody takes a cup down from a peg.')
change(174,'Watch the hand reaching for it now.')
change(180,'Listen for the sound of the day’s work beginning.')
change(45,'A moment ago, she was explaining someone else’s nightmare. Now she’s in it.')
script='\n\n'.join(p[1:])+'\n'
(v/'narration.txt').write_text(script)
ends=[6,9,14,20,23,31,34,38,45,50,55,59,63,69,76,82,88,96,103,108,113,117,122,129,137,145,150,157,167,174,181]
a=1
with open('segments.csv','w') as f:
 w=csv.writer(f);w.writerow(['id','first_paragraph','last_paragraph','words','text_sha256','audio'])
 for i,b in enumerate(ends,1):
  s='\n\n'.join(p[a:b+1]);w.writerow([f'DR{i:02}',a,b,len(s.split()),hashlib.sha256(s.encode()).hexdigest(),'new']);a=b+1
  print(i,len(s.split()),end=' / ')
print(len(script.split()))
source=(shared/'voice_run/render.py').read_text().replace('!=23','!=31').replace('!=50','!=66').replace('Inana-voice','Dream-voice')
P('render.py').write_text(source)
with zipfile.ZipFile('Dream-input.zip','w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('ref.wav',zipfile.ZipFile(shared/'Inana-input.zip').read('ref.wav'))
 z.write('segments.csv');z.write('render.py');z.write(v/'narration.txt','narration.txt')
 z.write('../../../../Build/voice-studio/align_clip.py','align_clip.py')
 for q in P('../../../../Build/voice-studio/studio').glob('*.py'):z.write(q,'studio/'+q.name)
