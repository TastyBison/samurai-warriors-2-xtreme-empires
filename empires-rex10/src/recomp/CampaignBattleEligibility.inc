// Preserve native battle predicates and troop thresholds. Only these audited
// count-only enumerators visit the separately allocated campaign records.
void sw2e_extra_battle_cursor(PPCRegister& officer) {
  if(officer.u32==415 && sw2e::officers::ExtraRecord(416)) officer.u64=416;
}
void sw2e_extra_battle_continue(PPCCRRegister& condition,PPCRegister& officer) {
  if((officer.u32==415 && sw2e::officers::ExtraRecord(416)) ||
     (officer.u32==417 && sw2e::officers::ExtraRecord(417))) {
    condition.lt=true;condition.eq=false;condition.gt=false;
  }
}
// Match stock unique characters: classified as general-only, and reject the
// native role=1 (lieutenant) assignment at its existing named-character gate.
bool sw2e_xl_general_only(uint32_t officer) {
  if(!sw2e::xl::Extended()) return false;
  switch(officer) {
    case 104:case 105:case 169:case 221:case 416:case 417:return true;
    default:return false;
  }
}
void sw2e_xl_general_class(PPCCRRegister& condition,PPCRegister& officer) {
  if(sw2e_xl_general_only(officer.u32)) {
    condition.lt=true;condition.eq=false;condition.gt=false;
  }
}
void sw2e_xl_lieutenant_exclude(PPCCRRegister& condition,PPCRegister& officer) {
  if(sw2e_xl_general_only(officer.u32)) {
    condition.lt=false;condition.eq=false;condition.gt=true;
  }
}
void sw2e_xl_lieutenant_biased(PPCCRRegister& condition,PPCRegister& index) {
  PPCRegister officer{};officer.u64=index.u32+28;
  sw2e_xl_lieutenant_exclude(condition,officer);
}

// The actual Invade/Defend picker uses a separate geography-filtered output
// list (82196F20), rather than the earlier count-only strategy checks.
// Keep its native 415-result capacity even when visiting private records.
void sw2e_extra_candidate_continue(PPCCRRegister& condition,PPCRegister& officer,
                                  PPCRegister& count,PPCRegister& output) {
  if(output.u32 && count.u32>=415) return;
  sw2e_extra_battle_continue(condition,officer);
}

// Bounded, event-only evidence of the real normal-campaign handoff. No per-frame
// scans, memory writes or changes to the native transition are involved.
void sw2e_extra_roster_copy_trace(PPCRegister& side,PPCRegister& count,PPCRegister& end) {
  static unsigned seen{};
  if(seen>=8 || side.u32>1 || count.u32<1 || count.u32>9 ||
     !sw2e::officers::GraciaEnabled()) return;
  auto* base=REX_KERNEL_MEMORY()->virtual_membase();
  const uint32_t source=end.u32-count.u32*4;
  if(!sw2e::hooks::GuestRangeIsCommitted(base,source,count.u32*4,false)) return;
  bool imported=false;
  for(unsigned i=0;i<count.u32;++i) {
    const uint32_t id=REX_LOAD_U32(source+i*4);
    imported|=id==416||id==417;
  }
  if(!imported) return;
  ++seen;
  const uint32_t slots=0x82900CA8+side.u32*16;
  REXLOG_WARN("SM2 XL campaign roster handoff: side={} count={} slots={}/{}/{}/{}/{}/{}/{}/{}",
    side.u32,count.u32,REX_LOAD_U16(slots),REX_LOAD_U16(slots+2),
    REX_LOAD_U16(slots+4),REX_LOAD_U16(slots+6),REX_LOAD_U16(slots+8),
    REX_LOAD_U16(slots+10),REX_LOAD_U16(slots+12),REX_LOAD_U16(slots+14));
}
