namespace {
thread_local bool xl_scene_condition{},xl_scene_dialogue{};
thread_local unsigned xl_scene_speaker{};
unsigned ExtraSceneUnit(uint32_t unit,uint8_t* base) {
  if(!sw2e::xl::Extended() || unit>=597) return 0;
  const uint32_t units=REX_LOAD_U32(0x827A6B80);if(!units) return 0;
  const uint32_t row=units+unit*44;
  if(REX_LOAD_U8(row+6)==66 && REX_LOAD_U8(row+7)==112) return 3;
  if(REX_LOAD_U8(row+6)==67 && REX_LOAD_U8(row+7)==113) return 4;
  if(REX_LOAD_U8(row+6)==68 && REX_LOAD_U8(row+7)==114 && sw2e::officers::ExtraRecord(416)) return 1;
  if(REX_LOAD_U8(row+6)==69 && REX_LOAD_U8(row+7)==115 && sw2e::officers::ExtraRecord(417)) return 2;
  return 0;
}
unsigned ExtraSceneActor(uint32_t slot,uint8_t* base) {
  if(!sw2e::xl::Extended() || slot>=32) return 0;
  const uint32_t side=REX_LOAD_U32(0x8274B9E8);if(side>=2) return 0;
  const uint32_t scene=0x8274BAD8+side*96;
  if(slot>=REX_LOAD_U32(scene+52)) return 0;
  const uint32_t actors=REX_LOAD_U32(scene),bodies=REX_LOAD_U32(scene+24);
  if(!actors || !bodies || !REX_LOAD_U32(actors+slot*4)) return 0;
  const uint32_t body=REX_LOAD_U16(bodies+slot*2);
  if(body==66) return 3;
  if(body==67) return 4;
  if(body==68 && sw2e::officers::ExtraRecord(416)) return 1;
  if(body==69 && sw2e::officers::ExtraRecord(417)) return 2;
  return 0;
}
const char* InlineSceneSubtitle(unsigned character,unsigned event,const char* original,unsigned* selected=nullptr) {
  static constexpr const char* originals[2][3]={
    {"They know not their place in history - eliminate them!",
     "Infernal fires of chaos - they will be extinguished!",
     "For the Asakura, I swear to drown the enemy in blood!"},
    {"Let's show them how tough we can be!","Show me the fire in your souls!",
     "My spear will not fall until the very last!"}
  };
  static constexpr const char* authored[4][2][3]={
    {{"Everyone, stay together! Let's bring this fighting to an end!",
      "We can protect this land if we all do our best!",
      "I won't let anyone hurt the people counting on us!"},
     {"Let's show them what we can do together!","Don't give up! I believe in all of you!",
      "I'll keep fighting until everyone is safe!"}},
    {{"Their conduct is most unbecoming. Put an end to this disturbance!",
      "This tiresome disorder has gone on quite long enough.",
      "For the honour of the Imagawa, let us claim a splendid victory!"},
     {"Come, everyone! Let us show them a truly distinguished performance!",
      "Steady yourselves! A graceful victory is well within our reach.",
      "I shall uphold the dignity of my house to the very last!"}},
    {{"They picked the wrong fight! Let's drive them back!","We'll put an end to this chaos with our own hands!","I'll stake my life on the people counting on us!"},
     {"Come on! Show them what we're made of!","Let me hear that fighting spirit!","I won't back down until this fight is over!"}},
    {{"Let our defiance shatter their ambition.","No flame of tyranny shall silence our song.","We shall leave our mark upon this age."},
     {"Raise your voices. Let our resolve resound.","Show them the strength of an unbroken spirit.","Our song will endure to the very last."}}
  };
  if(character<1 || character>4 || event<25 || event>26 || !original) return nullptr;
  for(unsigned slot=0;slot<3;++slot)
    if(!std::strcmp(original,originals[event-25][slot])) {
      if(selected) *selected=slot;
      return authored[character-1][event-25][slot];
    }
  return nullptr;
}
const char* SceneSubtitle(unsigned character,unsigned event,unsigned slot) {
  static constexpr const char* short_lines[4][11][2]={
    {{"All right!","I understand!"},{"You can count on me!","I'll do my very best!"},
     {"Really? Thank you!","I'm so happy!"},{"All right, then!"},{"I'm sorry, but that won't do."},
     {"I suppose there's no other way..."},{"Please, spare everyone else."},
     {"Don't give up! We can still do this!"},{"Let's win this together!"},
     {"Everyone, let's go!"},{"There's so much to discover! Let's make a better world!"}},
    {{"Very well.","Indeed."},{"Leave the matter in my hands.","I shall attend to it."},
     {"How very thoughtful of you.","You have my thanks."},{"That will do nicely."},
     {"I fear that proposal simply will not do."},{"Most regrettable, but necessary."},
     {"I concede. Let there be no further unpleasantness."},{"Compose yourselves! This is no time to falter!"},
     {"Let us bring this battle to a graceful conclusion."},{"Forward! A splendid victory awaits!"},
     {"Let us create a land worthy of the Imagawa name."}},
    {{"All right!","Got it!"},{"Leave it to me!","I won't let you down!"},{"Thanks!","I owe you one!"},{"Sounds good!"},{"Sorry. I can't agree to that."},{"Dammit... We'll find another way."},{"I surrender. Spare my men."},{"Stand firm! We're not finished!"},{"Let's win this together!"},{"Forward! Give it everything!"},{"I'll fight for a land we can be proud of!"}},
    {{"Understood.","Very well."},{"I shall see it done.","Let my resolve answer."},{"You have my thanks.","I shall remember your kindness."},{"Our paths align."},{"I cannot follow that path."},{"A setback. Our song continues."},{"I yield. Let my people live."},{"Do not let your spirit falter."},{"Let our voices rise as one."},{"Onward. Make your defiance heard."},{"Let us build a land where no spirit is bound."}}
  };
  static constexpr const char* speeches[4][5]={
    {"Everyone, stay together! We'll make a world where nobody has to be afraid!",
     "There's so much I still have to learn. But I know I want to help people!",
     "If we all do our best, I'm sure we can bring peace to the land!",
     "I'm Gracia! Let's discover a brighter future together!",
     "All right, everyone! Let's show them what we can do!"},
    {"Steady yourselves! A splendid victory requires proper composure.",
     "I shall restore dignity and order to this troubled land.",
     "Come, everyone! Let us finish this tiresome fighting and return to finer pursuits.",
     "I am Yoshimoto Imagawa. Let all the land behold the grace of my house!",
     "Now, let us bring this little battle to a most satisfactory conclusion."},
    {"Stay with me! We'll win this together!","I'm still learning. But I know I won't abandon the people who trust me!","We'll make a land where strength protects the weak!","I'm Toshiie Maeda! I'll give this fight everything I've got!","Come on! Let's show them what we're made of!"},
    {"Stand firm. Let no tyrant silence your spirit.","Our struggle shall leave its song upon this age.","Let every voice be heard in the land we create.","I am Motochika Chosokabe. Hear the strength of my defiance.","Raise your voices. Let our resolve decide this battle."}
  };
  static constexpr const char* praise[4][3]={
    {"You're amazing! There's so much I can learn from you!","With everyone helping, we can do anything!","I'll do my best to help you bring peace!"},
    {"A most impressive display. Your reputation is well deserved.","With such talent in my service, victory should be quite effortless.","I shall lend my distinguished name to your noble undertaking."},
    {"That was one hell of a fight!","With you at my side, we can take on anyone!","I'll give you everything I've got!"},
    {"Your spirit has left its mark upon this age.","Our voices together shall overcome any silence.","I shall lend my resolve to your cause."}
  };
  static constexpr const char* later[4][5][3]={
    {{"We're a little closer to peace!","There's still more to do. Let's keep going!"},
     {"Look how far we've come together!","Soon, everyone will be able to smile again!"},
     {"Everyone is counting on us!","Let's make this a land where people can live happily!"},
     {"We couldn't have done this without all of you!","You've taught me so much!","I'll keep doing my very best for everyone!"},
     {"At last, peace! There's so much to see and learn now!","Let's protect the happiness we've found together!","May everyone live happily in this wonderful land!"}},
    {{"A pleasing result. Our influence continues to grow.","There is still much to arrange before we may truly rest."},
     {"Our domains are becoming quite magnificent.","The Imagawa name shall soon be known throughout the land."},
     {"Even the heavens must admire our splendid achievements.","A peaceful realm of refinement is nearly within our grasp."},
     {"Your accomplishments are most worthy of praise.","You have brought great distinction to our cause.","With such loyal service, our realm is in excellent hands."},
     {"At last, a land at peace. We may return to life's finer pleasures.","Let us preserve this harmony for generations to come.","Now, surely there is time for a proper game of kemari?"}},
    {{"Another step forward!","We've still got work to do!"},{"Look how far we've come!","Let's keep pushing for everyone back home!"},{"Everyone's counting on us!","We'll make this a land worth fighting for!"},{"You really came through for us!","I couldn't have done it without you!","I'll repay that trust with everything I've got!"},{"We did it! The fighting is finally over!","Let's protect the peace we won together!","Now we can build something worth passing on!"}},
    {{"Our song reaches further.","There are still voices waiting to be heard."},{"Our defiance has carried us far.","Let no victory make us deaf to the people."},{"A new age draws near.","We must make it a land of unbound spirits."},{"Your resolve has shaped this victory.","The age will remember your song.","I shall not forget the strength you lent us."},{"The clash of war falls silent at last.","Let every spirit find its own voice in this peaceful land.","May our song endure beyond this age."}}
  };
  if(character<1 || character>4 || slot>=5) return nullptr;
  const unsigned c=character-1;
  if(event<=10) return slot<2?short_lines[c][event][slot]:nullptr;
  if(event>=12&&event<=14) return speeches[c][slot];
  if(event>=16&&event<=18) return slot<3?praise[c][slot]:nullptr;
  if(event>=20&&event<=24) return slot<3?later[c][event-20][slot]:nullptr;
  return nullptr;
}
}

// This is the event weapon constructor, separate from battle equipment.
extern "C" REX_FUNC(sub_821F4628) {
  const unsigned character=ExtraSceneUnit(ctx.r5.u32,base);
  if(character==1 || character==4) {
    REX_STORE_U32(ctx.r4.u32,0);REX_STORE_U32(ctx.r4.u32+4,0);
    return;
  }
  __imp__sub_821F4628(ctx,base);
}
extern "C" REX_FUNC(sub_821F4378) {
  // Player copies590/591 can still carry Yukimura's equipment byte. Resolve
  // Yoshimoto's own ceremonial sword template for event attachments only.
  const unsigned character=ExtraSceneUnit(ctx.r4.u32,base);
  if(character==2) ctx.r4.u64=596;
  if(character==3) ctx.r4.u64=221;
  __imp__sub_821F4378(ctx,base);
}
extern "C" REX_FUNC(sub_821EE1D0) {
  const bool previous=xl_scene_condition;xl_scene_condition=true;
  __imp__sub_821EE1D0(ctx,base);xl_scene_condition=previous;
}
extern "C" REX_FUNC(sub_821E6058) {
  if(xl_scene_condition) {
    const unsigned character=ExtraSceneUnit(ctx.r3.u32,base);
    if(character==2 || character==3 || character==4) {ctx.r3.u64=character==3?0:3;return;}
    // Keep native custom identities/voices while selecting a valid event pose.
    const uint32_t motion=sw2e::edit::CustomMotion(ctx.r3.u32,base);
    if(motion==112 || motion==113 || motion==114 || motion==115) {
      ctx.r3.u64=motion==112?0:motion==114?5:3;return;
    }
  }
  __imp__sub_821E6058(ctx,base);
}
extern "C" REX_FUNC(sub_821EF028) {
  const bool previous=xl_scene_dialogue;const unsigned speaker=xl_scene_speaker;
  xl_scene_dialogue=true;xl_scene_speaker=0;
  __imp__sub_821EF028(ctx,base);
  xl_scene_dialogue=previous;xl_scene_speaker=speaker;
}
extern "C" REX_FUNC(sub_821EF220) {
  const bool previous=xl_scene_dialogue;const unsigned speaker=xl_scene_speaker;
  xl_scene_dialogue=true;xl_scene_speaker=0;
  __imp__sub_821EF220(ctx,base);
  xl_scene_dialogue=previous;xl_scene_speaker=speaker;
}
extern "C" REX_FUNC(sub_821E5580) {
  if(xl_scene_dialogue) {
    xl_scene_speaker=ExtraSceneUnit(ctx.r3.u32,base);
    if(xl_scene_speaker) {
      // Oichi/Mitsuhide provide the native facial timing reference only.
      // Their words are replaced below and their audio is never scheduled.
      ctx.r3.u64=xl_scene_speaker==1?5:xl_scene_speaker==3?1:3;return;
    }
  }
  __imp__sub_821E5580(ctx,base);
}
extern "C" REX_FUNC(sub_821ED678) {
  const unsigned slot=ctx.r4.u32,event=REX_LOAD_U32(0x8274A06C);
  __imp__sub_821ED678(ctx,base);
  if(!xl_scene_dialogue || !xl_scene_speaker) return;
  const char* text=SceneSubtitle(xl_scene_speaker,event,slot);if(!text) return;
  // Keep the original @voice label as a facial-animation lookup, not audio.
  const uint32_t original=ctx.r3.u32;
  char caption[134]{};size_t length=std::strlen(text);
  if(length>120) return;
  std::memcpy(caption,text,length);
  for(unsigned i=0;i<134;++i) {
    const uint8_t ch=REX_LOAD_U8(original+i);if(!ch) break;
    if(ch!='@') continue;
    caption[length++]='@';
    for(unsigned j=i+1;j<134 && length<133;++j) {
      const uint8_t digit=REX_LOAD_U8(original+j);
      if(digit<'0'||digit>'9') break;
      caption[length++]=char(digit);
    }
    break;
  }
  static const uint32_t storage=REX_KERNEL_MEMORY()->SystemHeapAlloc(4*27*5*134);
  if(!storage || event>=27 || slot>=5) return;
  const uint32_t address=storage+((xl_scene_speaker-1)*27*5+event*5+slot)*134;
  std::memcpy(base+address,caption,sizeof caption);ctx.r3.u64=address;
}
extern "C" REX_FUNC(sub_821F7198) {
  if(xl_scene_dialogue && xl_scene_speaker) {
    // Native setter normally schedules its selected male/female reference
    // recording. No matching XL scene recording is assigned: keep it silent.
    //5240 is the native finished/silent sentinel used by821F7230. A negative
    // cue would pass the sound routine's signed upper-bound check.
    REX_STORE_U32(ctx.r3.u32+76,5240);return;
  }
  __imp__sub_821F7198(ctx,base);
}

// The inline scene opcode selects a raw record before its voice setter.
// Preserve that record and its relative facial-data pointer; replace only the
// final displayed caption after native821EF3B4 has stored raw+4 at command+32.
void sw2e_xl_inline_scene_speaker(PPCRegister& stack) {
  if(!xl_scene_dialogue) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  xl_scene_speaker=ExtraSceneActor(REX_LOAD_U16(stack.u32+80),base);
}
void sw2e_xl_inline_scene_caption(PPCRegister& command) {
  if(!xl_scene_dialogue || !xl_scene_speaker) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t original=REX_LOAD_U32(command.u32+32);if(!original) return;
  char bounded[134]{};
  unsigned length=0;
  for(;length<133;++length) {bounded[length]=char(REX_LOAD_U8(original+length));if(!bounded[length]) break;}
  if(length==133) return;
  unsigned index=0;
  const char* text=InlineSceneSubtitle(xl_scene_speaker,REX_LOAD_U32(0x8274A06C),bounded,&index);
  if(!text) return;
  static const uint32_t storage=REX_KERNEL_MEMORY()->SystemHeapAlloc(4*2*3*134);
  if(!storage) return;
  // Each raw quote has a stable, separate allocation; simultaneous captions
  // cannot overwrite each other. No native script or facial data is modified.
  const uint32_t event=REX_LOAD_U32(0x8274A06C);
  const uint32_t address=storage+((xl_scene_speaker-1)*6+(event-25)*3+index)*134;
  std::memset(base+address,0,134);std::memcpy(base+address,text,std::strlen(text));
  REX_STORE_U32(command.u32+32,address);
}
