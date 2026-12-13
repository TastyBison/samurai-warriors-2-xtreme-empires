"""Build native XMA/subtitle assets from user-owned XL recordings.
The subtitle parser stores @N as N-1. Do not repeat the old extraction offset.
"""
from pathlib import Path
import struct,json,re,hashlib,subprocess,shutil
from xl_roster_inventory import Archive,ROOT
from export_voice_text_review import groups,sections,caption,HINTS
DEST=ROOT/'Voice Line Mapping/Installed dialogue';DEST.mkdir(exist_ok=True)
OUT=DEST/'Audio';OUT.mkdir(exist_ok=True)
# Ordered slots26..91. Reserved personal slots14..25 remain empty.
AUTHORED={
'Toshiie':[
"We've got them on the run! Keep pushing!","An even fight? Good! Let's settle it!","We're going to need something to overcome these numbers.","Fall back! We'll get another chance!","Forward! Show them what we're made of!","Stand your ground! We can hold them!","Get over here! We fight better together!","You do what you must.","Pull back! Don't throw your lives away!","That officer won't be troubling us again!","This base is ours! Who's next?","You look like a fighter worth knowing!","That's how it's done! Follow their lead!","Dammit... I can't believe I lost!","Let go! I'm not finished yet!","I've let everyone down...","That's all I've got... Take care of the rest.","That loss hurts. We have to pull together!","Lend me your strength! We'll drive them back!","Let's smash through those defenses!","Has anyone got what it takes to stop me?!","A new lord, then. I'll fight with everything I've got!","You're all mine!","I could use a hand over here!","Watch our rear! They're slipping past us!","Leave this side to me!","I'll protect you! Stay close!","Come on! We can't quit now!","Watch this! I'll show you some real strength!","No... not yet...","Charging in alone? You've got some nerve!","You won't get past me!","I think you look like a pretty decent first scalp!","This is it! Give them everything!","We can still do this!","Let's knock them flat!","All right! Time to finish this!","You're pushing too far! Get back!","One big push! That's all we need!","You really saved my hide!","Thanks! I owe you one!","I'll take that base!","That one's mine! I'll handle them!","Keep our bases safe!","I'm not about to abandon the people counting on me!","Keep watch! Don't let anyone slip through!","Get ready! We're moving out soon!","Pull together! Stay with me!","Together! Let's break their line!","Come on! Hit them hard!","I'll keep them busy! Hold this position!","Keep this place safe while I'm away!","I'm coming! Save some for me!","Nobody takes this base while I'm here!","We have to retreat! Stay together!","Not so fast! I'm not done with you!","Let's see how they like this!","Hold the line! Don't give them an inch!","Come on! Get moving!","Try me! I'll give you something to fear!","What's wrong? Lost your nerve?","You shut your mouth! What do you know of me?!","Nice try. You'll have to do better than that!","Show me that fighting spirit!","Get back up! We need you!","Now this is a battle worth fighting!"],
'Motochika':[
"The tide turns in our favor. Press onward.","Neither side yields. Let our resolve decide it.","Such numbers - and true soldiers, not mere dogs...","Withdraw. Our defiance does not end here.","Bite, my army of bats. Leave your teeth-marks in the history of the age.","Stand firm. Let them break against our resolve.","Gather. Let our scattered voices become one.","Choose your own path. Make your defiance heard.","Fall back. Preserve the strength to resist again.","Another foe's ambition falls silent.","This base will carry our song now.","Your spirit has a voice worth hearing.","Follow that example. Let your own spirit answer.","So this is the limit of my defiance...","You may bind my hands. You will not bind my spirit.","I have fallen short of the song I wished to leave.","Carry our song beyond this place...","A bitter loss. Yet the song must continue.","Join your voice to ours. We shall resist together.","Break their defenses. Let no wall silence us.","You have come far. Come no farther.","A different banner. The same unbroken spirit.","Face me. Let us hear the truth of your resolve.","Our line falters. Lend us your strength.","They circle behind us. Do not let our song be silenced.","I shall hold this passage. Continue onward.","I will shield your resolve from their oppression.","Lift your head. Your song is not yet ended.","Hear the strength of our defiance.","Even now... my spirit will not yield...","One voice against an army? Show me its strength.","Your advance ends at the edge of my resolve.","This is no ordinary bully we're dealing with.","This moment shall give our defiance its meaning.","We shall endure. We must.","Let our resistance shake their ranks.","Now. Let the tide of defiance sweep them away.","Do not let courage become waste. Withdraw.","A single act of resolve can turn this tide.","Your aid has kept our song alive.","You have my thanks. Our voices shall answer together.","That base shall become a stage for our defiance.","I shall break that enemy's advance.","Protect our bases. Preserve our foothold.","The spirit we share must never be abandoned.","Watch the shadows. Their raiders seek a silent victory.","Prepare yourselves. Our answer comes soon.","Gather again. Our song needs every voice.","Strike together. Let our resolve resound.","Let them hear the full force of our answer.","I shall occupy their attention. Guard this ground.","Keep this place secure until I return.","I shall join you. Let our voices rise together.","This ground shall not be yielded.","We withdraw, but our defiance remains.","You will not escape the answer you have earned.","We've shown them more than enough courtesy already.","Hold firm. Let no threat shake your spirit.","Advance. History will not wait for us.","You disappoint me... Why would a man of such ability prostrate himself like a serf before these oppressors?","Their courage has deserted them. Press onward.","You mistake my restraint for weakness.","Empty words cannot govern my spirit.","Raise your voices. Let them hear that we still stand.","Rise again. Your song is not finished.","Let this battle leave its mark upon the age."],
'Gracia':[
"We're winning! Let's keep going!","An even match! I wonder who'll surprise us first?","There are so many of them... We'll have to think of something!","Everyone, fall back! We can try again!","Come on! Let's go see what they're hiding!","We have to protect this place!","Everyone, over here! Let's stay together!","Do what you think is best! I'll do my part!","Let's get out of here before anyone else gets hurt!","We caught an enemy officer!","We did it! This base is ours!","You look really strong! I want to see what you can do!","Did you see that? We should learn from them!","Oh... I lost?","Hey! Let me go!","I thought I could do better than this...","Please... look after everyone for me.","That didn't go well... But we can't give up!","Let's help each other! We'll be stronger together!","We'll have to find a way through those defenses!","You made it this far? Then I'll stop you!","A new lord? I'll do my best to help!","So you're the one in charge! Let's see what you can do!","A little help, please!","Look behind us! They're coming around!","I'll cover you! Just keep going!","I'll protect you! Don't worry!","Come on, everyone! We can still win!","Just watch! I've learned a few things!","I... can't...","All by yourself? That's awfully brave!","Sorry! I can't let you through!","You're strong! I suppose I'll have to be even stronger!","This is our chance! Let's give it everything!","We can do this! I know we can!","Come on! Don't let them push us back!","Everyone, together! Let's finish this!","You're too far ahead! Come back!","We need to do something big!","You saved me! Thank you so much!","Thank you! I'm glad you're here!","I'll go and take that base!","I'll take care of that enemy!","We must keep our bases safe!","We can't abandon the people counting on us!","Keep an eye out! They might sneak past us!","Get ready! We're going to attack soon!","Everyone, come back together!","Let's do this together!","Come on! We can push them back!","I'll keep them busy! Please look after this place!","Please guard this place while I'm gone!","I'm coming to help!","We won't let them take this base!","We should retreat! Everyone, stay safe!","Wait! I'm not finished with you!","Let's see what this plan can do!","Hold on! We have to protect this place!","Hurry! We don't want to be late!","I won't let you scare my friends!","Oh! Did that frighten you?","Hey! You can't just say things like that!","You won't trick me that easily!","Don't give up! I believe in you!","Get up! We still need your help!","There's so much to learn from a battle like this!"],
}

ACTIVE_CHARACTERS=('Toshiie','Motochika','Gracia')

def build():
 xl=Archive('xl');mapping=json.loads((ROOT/'Voice Line Mapping/mapping-data.json').read_text(encoding='utf-8-sig'))
 shared={c['name']:c['xl_shared_comments'] for c in mapping['characters']}
 xgroups=groups(sections(xl.get(65))[2]);shared['Gracia']=[]
 for slot,raw in enumerate(xgroups[28]):
  text,tag=caption(raw)
  if text and tag.isdigit():shared['Gracia'].append(dict(xl_slot=slot,xl_voice_label=int(tag),text=text))
 characters={};clips={};cue_start=7793-409
 def clip(label):
  if label in clips:return clips[label]
  logical=label-1+2182;value=struct.unpack_from('>h',xl.rdata,0x88031b58-xl.rbase+logical*2)[0]
  assert value>=0;index=value-10000 if value>=10000 else value
  desc=xl.get(360 if value>=10000 else 359);row=struct.unpack_from('>5I',desc,8+index*20)
  assert row[0]==index
  source=xl.path.parent/'VO_DATXL.BIN' if value>=10000 else ROOT/'Samurai Warriors 2 (USA, Europe)/data/sw2_us/LINK_VODAT.BDX'
  with source.open('rb') as f:f.seek(row[1]*2048);original=f.read(row[3])
  assert original[:4]==b'RIFF'
  data=original;packet_cut={6724:17,6834:7}.get(label,0)
  if packet_cut:
   at=data.index(b'data');payload=data[at+8+packet_cut*2048:];data=bytearray(data[:at+8]+payload)
   struct.pack_into('<I',data,4,len(data)-8);struct.pack_into('<I',data,at+4,len(payload));data=bytes(data)
  path=OUT/f'X{label}.xma';path.write_bytes(data)
  info=dict(label=label,logical_cue=logical,descriptor_index=index,source_bank='XL' if value>=10000 else 'base',
            cue=cue_start+len(clips),file=path.name,packet_cut=packet_cut,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
  clips[label]=info
  return info
 for name in ACTIVE_CHARACTERS:
  lines=AUTHORED[name]
  assert len(lines)==66,(name,len(lines))
  rows=[dict(slot=i,text='',voice=-1,origin='reserved') for i in range(92)]
  for i,text in enumerate(lines,26):rows[i]=dict(slot=i,text=text,voice=-1,origin='custom character dialogue')
  for row in shared[name]:
   slot=row['xl_slot']
   if slot>13 or (name=='Toshiie' and slot>10):continue
   c=clip(row['xl_voice_label']);rows[slot]=dict(slot=slot,text=row['text'],voice=c['cue'],xl_label=c['label'],origin='XL shared comment')
  if name=='Toshiie':
   for slot,label,text in [(28,6724,lines[2]),(13,6749,"I'm the Devil Shibata's prodigal son! That's right, you should be scared!"),(48,6834,"You're all mine."),(46,6752,"Has anyone got what it takes to stop me?!"),(58,6280,"I think you look like a pretty decent first scalp!"),(87,6976,"You shut your mouth! What do you know of me?!"),(33,5888,'You do what you must.')]:
    c=clip(label);rows[slot]=dict(slot=slot,text=text,voice=c['cue'],xl_label=label,origin='user-selected XL recording')
  if name=='Motochika':
   for slot,label in [(82,6945),(64,6996),(28,7043),(58,7046),(30,7009),(13,7029)]:
    c=clip(label);rows[slot]['voice']=c['cue'];rows[slot]['xl_label']=label;rows[slot]['origin']='user-selected XL recording'
    # Spoken text stays in agreement with the selected recording.
   rows[82]['text']="We've shown them more than enough courtesy already."
   rows[64]['text']='We must simply fight fire with fire.'
   rows[28]['text']='Such numbers - and true soldiers, not mere dogs...'
   rows[58]['text']="This is no ordinary bully we're dealing with."
   rows[30]['text']='Bite, my army of bats. Leave your teeth-marks in the history of the age.'
   rows[13]['text']='You disappoint me... Why would a man of such ability prostrate himself like a serf before these oppressors?'
   for label in [6940,6947,6996]:clip(label) # preserved installed alternatives, not random rotation
  if name=='Gracia':
   c=clip(5367);rows[52]=dict(slot=52,text="If our commander is defeated we'll lose the battle! I have to save him!",voice=c['cue'],xl_label=5367,origin='user-selected protect officer')
  if name=='Toshiie':
   rows[11]['text']="Don't let me down! Show them what you can do!";rows[12]['text']="I won't let you get past me!"
  characters[name]=rows
 plan=dict(version=1,cue_start=cue_start,characters=characters,clips=list(clips.values()),
           notes=['Toshiie X6752 is installed in challenge/approaching-enemy slot46; an independent respawn-only trigger remains unproven.',
                  'Gracia X5367 retains commander wording; protection slot52 is used rather than all ally-joining orders.',
                  'Custom text without a matching recording is silent; no synthetic or generic replacement voices.'])
 (DEST/'dialogue-plan.json').write_text(json.dumps(plan,indent=2,ensure_ascii=True)+'\n')
 # Native table wrapper file: five characters x92 strings. Each retains00 controls.
 strings=[]
 for name in ACTIVE_CHARACTERS:
  for r in characters[name]:strings.append(('00'+r['text']+(('@'+str(r['voice']+1)) if r['voice']>=0 else '')).encode('cp1252')+b'\0')
 head=bytearray(b'XLDG'+struct.pack('>III',1,3,92));offset=16+4*len(strings)
 for s in strings:head+=struct.pack('>I',offset);offset+=len(s)
 head+=b''.join(strings)
 (DEST/'dialogue.bin').write_bytes(head)
 # All3393 native shared-comment cues have an unambiguous slot across42 groups.
 native={}
 for group in groups(sections(Archive('empires').get(65))[2]):
  assert len(group)==92
  for slot,raw in enumerate(group):
   text,tag=caption(raw)
   if text and tag.isdigit():
    cue=int(tag)-1;assert 0<=cue<3576
    if cue in native:assert native[cue]==slot
    native[cue]=slot
 (DEST/'native-comment-slots.bin').write_bytes(b'XLNS'+struct.pack('>II',1,3576)+b''.join(struct.pack('>i',native.get(i,-1)) for i in range(3576)))
 print(json.dumps(dict(characters=len(characters),clips=len(clips),spoken_slots=sum(r['voice']>=0 for rows in characters.values() for r in rows),strings=len(strings))))
 return plan
if __name__=='__main__':build()
