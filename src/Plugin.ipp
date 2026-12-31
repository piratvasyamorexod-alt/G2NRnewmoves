#pragma once
#include "sprint_state.hpp"
#include "gait_mode.hpp"
#include "r3_tap.hpp"
#include "save_filter.hpp"
#include "climb_slots.hpp"
#include "climb_gate.hpp"
#include "TurnT2.hpp"
#include "FallPose.hpp"
#include "NativeFallSlots.hpp"
#include "turn_guard.hpp"
#include "U2Trace.hpp"
#include "VaultProbe.hpp"
#include <locale>
#include <iomanip>
#include <cstring>
#include <array>
#include <climits>
#include <cmath>
#include <cstdint>
#include <initializer_list>
#include <fstream>
#include <filesystem>
#include <cstdio>
#include <utility>
#include <string_view>
namespace GOTHIC_NAMESPACE {
namespace {
constexpr unsigned long HumanChecksum=0xc63488c2UL;
const char* Overlay="G2NR_SPRINT.MDS";
constexpr char WadeOverlay[]="G2NR_SPRINT_WADE.MDS";
constexpr char WadeProto[]="G2NR_SPRINT_WADE";
constexpr const char* WadeNames[]={"S_WALKWL","T_WALK_2_WALKWL","T_WALKWL_2_WALK"};
const char* LandOverlay="G2NR_SPRINT_LAND.MDS";
const char* AcroLandOverlay="G2NR_SPRINT_ALAND.MDS";
const char* FallOverlay="G2NR_SPRINT_FALL.MDS";
const char* MagFallOverlay="G2NR_SPRINT_MFALL.MDS";
// ZenGin caches references to animation prototypes beyond active channels.
// Keep one reference per exact owned prototype (and its root) until process
// exit. Native Load is filename-cached, so this is deliberately bounded.
constexpr std::array<const char*,21> OwnedNames={"G2NR_SPRINT","G2NR_SPRINT_LAND","G2NR_SPRINT_ALAND",
    "G2NR_SPRINT_FALL","G2NR_SPRINT_MFALL","G2NR_SPRINT_WADE","G2NR_SPRINT_CLIMB","G2NR_SPRINT_MCLIMB","G2NR_SPRINT_LCLIMB",
    "G2NR_SPRINT_R3","G2NR_SPRINT_R3_LAND","G2NR_SPRINT_R3_ALAND","G2NR_SPRINT_R3_FALL","G2NR_SPRINT_R3_MFALL","G2NR_SPRINT_R3_CLIMB","G2NR_SPRINT_R3_MCLIMB","G2NR_SPRINT_R3_LCLIMB",
    "G2NR_SPRINT_FAITH","G2NR_SPRINT_MFAITH","G2NR_SPRINT_HARD_RUN","G2NR_SPRINT_HARD_STAND"};
zCModelPrototype* pinnedRoot=nullptr;
std::array<zCModelPrototype*,OwnedNames.size()> pinnedProtos{};
bool pinRejected=false;
bool previousBraking=false;
ULONGLONG r3TraceBrakeStart=0;
zCModel* r3TraceBrakeModel=nullptr;
zVEC3 r3TraceBrakePosition;
ULONGLONG disabledBrakeSince=0;
zCModel* disabledBrakeModel=nullptr;
bool landOverlayFailed=false, fallOverlayFailed=false, wadeOverlayFailed=false;
std::uintptr_t lastLandSignature=0, lastWadeSignature=0;
bool lastWadeAllowed=false;
G2NRSprint::State state;
bool gaitR3=false,r3Failed=false,potionMismatchLogged=false;
bool MotionEnabled() { return state.enabled || gaitR3; }
const char* ModeProto(const char* base) {
    if (!gaitR3) return base;
    if (std::strcmp(base,"G2NR_SPRINT_LAND")==0) return "G2NR_SPRINT_R3_LAND";
    if (std::strcmp(base,"G2NR_SPRINT_ALAND")==0) return "G2NR_SPRINT_R3_ALAND";
    if (std::strcmp(base,"G2NR_SPRINT_FALL")==0) return "G2NR_SPRINT_R3_FALL";
    if (std::strcmp(base,"G2NR_SPRINT_MFALL")==0) return "G2NR_SPRINT_R3_MFALL";
    return base;
}
int RunFrames(){return gaitR3?57:33;}
float RunFPS(){return gaitR3?100.f:50.f;}
int LandingFrames(){return gaitR3?71:41;}
int FallFrames(){return gaitR3?79:49;}

bool changingWorld=false, shuttingDown=false;
oCNpc* knownHero=nullptr;
zCWorld* knownWorld=nullptr;
bool loggedUnsupported=false;
bool previousLanding=false;
int previousLandingBody=-1;

void Log(const char* line) {
    // GothicStarter may launch the game with the installation root as CWD.
    // Prefer the actual executable's directory rather than the CWD.
    wchar_t exe[32768]{};
    const DWORD n=GetModuleFileNameW(nullptr,exe,static_cast<DWORD>(sizeof(exe)/sizeof(exe[0])));
    std::ofstream file;
    if (n>0 && n<sizeof(exe)/sizeof(exe[0])) {
        const auto path=std::filesystem::path(exe).parent_path()/L"G2NRSprint.log";
        file.open(path,std::ios::app);
    }
    if (!file) { file.clear(); file.open("G2NRSprint.log",std::ios::app); }
    if (file) file << "[G2NRSprint 0.4.38] " << line << '\n';
}
bool Focus() {
    HWND window=GetForegroundWindow();
    return hWndApp && window && GetAncestor(window,GA_ROOT)==GetAncestor(hWndApp,GA_ROOT);
}
bool Eq(const zSTRING& s,const char* text) {
    return _stricmp(s.ToChar(),text)==0;
}
bool HasOverlay(const oCNpc& hero,const char* name) {
    for (int i=0;i<hero.activeOverlays.GetNumInList();++i)
        if (Eq(hero.activeOverlays[i],name)) return true;
    return false;
}
bool OwnOverlay(const oCNpc& hero) { return HasOverlay(hero,Overlay); }
bool PrototypeName(const zSTRING& name,const char* wanted) {
    std::string_view value(name.ToChar());
    const auto slash=value.find_last_of("\\/");
    if (slash!=std::string_view::npos) value.remove_prefix(slash+1);
    const auto dot=value.find_last_of('.');
    if (dot!=std::string_view::npos) value=value.substr(0,dot);
    return value.size()==std::strlen(wanted) && _strnicmp(value.data(),wanted,value.size())==0;
}
bool OwnPrototype(const zCModelPrototype* proto) {
    return proto && (PrototypeName(proto->modelProtoName,"G2NR_SPRINT") || PrototypeName(proto->modelProtoFileName,"G2NR_SPRINT")
        || PrototypeName(proto->modelProtoName,"G2NR_SPRINT_R3") || PrototypeName(proto->modelProtoFileName,"G2NR_SPRINT_R3"));
}
bool ModelHasOwn(zCModel* model) {
    if (!model) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (OwnPrototype(model->modelProtoList[i])) return true;
    return false;
}
bool NamedPrototype(const zCModelPrototype* proto,const char* name) {
    return proto && (PrototypeName(proto->modelProtoName,name) || PrototypeName(proto->modelProtoFileName,name));
}
bool LandingPrototype(const zCModelPrototype* proto) {
    return NamedPrototype(proto,"G2NR_SPRINT_LAND") || NamedPrototype(proto,"G2NR_SPRINT_ALAND")
        || NamedPrototype(proto,"G2NR_SPRINT_FALL") || NamedPrototype(proto,"G2NR_SPRINT_MFALL")
        || NamedPrototype(proto,"G2NR_SPRINT_R3_LAND") || NamedPrototype(proto,"G2NR_SPRINT_R3_ALAND")
        || NamedPrototype(proto,"G2NR_SPRINT_R3_FALL") || NamedPrototype(proto,"G2NR_SPRINT_R3_MFALL")
        || NamedPrototype(proto,"G2NR_SPRINT_FAITH") || NamedPrototype(proto,"G2NR_SPRINT_MFAITH")
        || NamedPrototype(proto,"G2NR_SPRINT_HARD_RUN") || NamedPrototype(proto,"G2NR_SPRINT_HARD_STAND");
}
bool HasLandingModel(zCModel* model,const char* name) {
    if (!model) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NamedPrototype(model->modelProtoList[i],name)) return true;
    return false;
}
bool Compatible(zCModel*);
bool WadeBusy(zCModel*);
bool WadeNativeBusy(zCModel*);
const zCModelAni* ProtoAni(const zCModelPrototype*,const char*);
bool ActiveByName(zCModel*,const char*);
bool ClimbBusy(zCModel*);
void AfterClimbAdvance(zCModel*);
bool ForwardHeld();
bool MovementSafe();
bool ConflictingRunOverlay(zCModel*);
void RemoveNativeFallVariants();
bool RootAllowed(zCModel* model) {
    if (!model || model->modelProtoList.GetNumInList()<1) return false;
    auto* root=model->modelProtoList[0];
    return root && root->nodeListChecksum==HumanChecksum && root->nodeList.GetNumInList()==34
        && !root->baseModelProto && (!pinnedRoot || root==pinnedRoot);
}
bool PinPresentOwn(zCModel* model) {
    if (!RootAllowed(model)) return false;
    auto* root=model->modelProtoList[0];
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];
        for (std::size_t n=0;n<OwnedNames.size();++n) {
            if (!NamedPrototype(p,OwnedNames[n])) continue;
            if (p->baseModelProto!=root || p->refCtr<=0 || p->refCtr==INT_MAX
                || (pinnedProtos[n] && pinnedProtos[n]!=p)) return false;
            if (!pinnedRoot) {
                if (root->refCtr<=0 || root->refCtr==INT_MAX) return false;
                ++root->refCtr; pinnedRoot=root; Log("retained humanoid root for process lifetime");
            }
            if (!pinnedProtos[n]) {
                // AddRef is inline in the native API and in zModelProtoExtender.
                // Keep exactly one reference, never release during a world reset.
                ++p->refCtr; pinnedProtos[n]=p;
                char msg[128]{};
                std::snprintf(msg,sizeof(msg),"retained %s (refs=%d)",OwnedNames[n],p->refCtr);
                Log(msg);
            }
        }
    }
    return true;
}
bool PrepareOwnedApply(zCModel* model) {
    if (pinRejected || !RootAllowed(model) || !PinPresentOwn(model)) return false;
    auto* root=model->modelProtoList[0];
    if (!pinnedRoot) {
        if (root->refCtr<=0 || root->refCtr==INT_MAX) return false;
        ++root->refCtr; pinnedRoot=root; Log("retained humanoid root for process lifetime");
    }
    return true;
}
bool ApplyOwned(const char* mds) {
    if (!player || !PrepareOwnedApply(player->GetModel())) return false;
    player->ApplyOverlay(zSTRING(mds));
    if (!PinPresentOwn(player->GetModel())) {
        pinRejected=true;Log("owned prototype identity mismatch; new overlays disabled");
        return false;
    }
    return true;
}
bool RemoveOwned(const char* mds) {
    if (!player || !player->GetHomeWorld()) return false;
    auto* model=player->GetModel();
    bool present=false;
    if (model) for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        for (auto* name : OwnedNames)
            if (NamedPrototype(model->modelProtoList[i],name)) present=true;
    // A transformed/unsupported model can retain the NPC's overlay-name list,
    // yet have no actual owned prototype. Wait for the compatible root.
    if (!RootAllowed(model) && !present) return false;
    // An overlay already present after native loading must be retained too.
    // If identity is unknown, never remove an unretained animation resource.
    if (!PinPresentOwn(model)) {
        if (!pinRejected) Log("owned prototype identity mismatch on removal; disabled");
        pinRejected=true;
        return false;
    }
    player->RemoveOverlay(zSTRING(mds));
    return true;
}

bool NativeFallBusy(zCModel* model) {
    if(!model)return false;
    for(const char* name:{"S_FALLDN","S_FALL","S_FALLB","S_FALLEN","S_FALLENB","T_FALLDN_2_STAND","T_FALLEN_2_STAND","T_FALLENB_2_STAND"})
        if(ActiveByName(model,name))return true;
    return false;
}
bool LandingActive(zCModel* model) {
    if (!model) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];
        if (!LandingPrototype(p)) continue;
        for (const char* name : {"T_JUMP_2_RUNL","T_JUMP_2_MAGRUNL","T_FALLDN_2_RUNL","T_FALLDN_2_STAND"}) {
            const auto* ani=ProtoAni(p,name);
            if (ani && model->IsAniActive(const_cast<zCModelAni*>(ani))) return true;
        }
    }
    return false;
}
void RemoveFall() {
    if (!player || !player->GetHomeWorld()) return;
    RemoveNativeFallVariants();
    auto* model=player->GetModel();
    if (HasOverlay(*player,FallOverlay) || HasLandingModel(model,ModeProto("G2NR_SPRINT_FALL")))
        RemoveOwned(FallOverlay);
    model=player->GetModel();
    if (HasOverlay(*player,MagFallOverlay) || HasLandingModel(model,ModeProto("G2NR_SPRINT_MFALL")))
        RemoveOwned(MagFallOverlay);
}
void RemoveLanding() {
    RemoveFall();
    lastLandSignature=0;
    if (!player || !player->GetHomeWorld()) return;
    auto* model=player->GetModel();
    if (HasOverlay(*player,LandOverlay) || HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND")))
        RemoveOwned(LandOverlay);
    model=player->GetModel();
    if (HasOverlay(*player,AcroLandOverlay) || HasLandingModel(model,ModeProto("G2NR_SPRINT_ALAND")))
        RemoveOwned(AcroLandOverlay);
}
// Do not overwrite another mod's native jump or landing graph. The original
// Acrobatics overlay has a different rotation/landing pose, so use its own
// preserved roll and a separate matched transition rather than the standard one.
enum class LandVariant { None, Normal, Acrobatics };
const zCModelAni* ProtoAni(const zCModelPrototype* proto,const char* name) {
    if (!proto) return nullptr;
    for (int j=0;j<proto->protoAnis.GetNumInList();++j) {
        const auto* ani=proto->protoAnis[j];
        if (ani && Eq(ani->aniName,name)) return ani;
    }
    return nullptr;
}
bool OwnMotionActive(zCModel* model,bool brakeOnly) {
    if (!model) return false;
    constexpr std::array<const char*,8> names={"T_RUNL_2_RUN","T_RUNR_2_RUN",
        "T_MAGRUNL_2_MAGRUN","T_MAGRUNR_2_MAGRUN","S_RUNL","S_MAGRUNL",
        "T_RUN_2_RUNL","T_MAGRUN_2_MAGRUNL"};
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];
        if (!OwnPrototype(p)) continue;
        for (std::size_t n=0;n<(brakeOnly?4u:names.size());++n) {
            const auto* ani=ProtoAni(p,names[n]);
            if (ani && model->IsAniActive(const_cast<zCModelAni*>(ani))) return true;
        }
    }
    return false;
}
bool BrakingActive(zCModel* model) { return OwnMotionActive(model,true); }
bool NativeFrames(const zCModelPrototype* proto,const char* name,int frames) {
    const auto* ani=ProtoAni(proto,name);
    return ani && ani->aniType==zMDL_ANI_TYPE_NORMAL && ani->numFrames==frames
        && std::fabs(ani->fpsRate-25.f)<0.01f;
}
std::uintptr_t LandSignature(zCModel* model) {
    if (!model) return 0;
    auto sig=reinterpret_cast<std::uintptr_t>(model);
    for (int i=0;i<model->modelProtoList.GetNumInList();++i)
        sig=(sig*16777619u)^reinterpret_cast<std::uintptr_t>(model->modelProtoList[i]);
    return sig?sig:1;
}
LandVariant DetectLandingVariant(zCModel* model) {
    if (!model || model->modelProtoList.GetNumInList()<1) return LandVariant::None;
    auto* base=model->modelProtoList[0];
    // Only the verified original blend graph and frame layout are compatible.
    if (!NativeFrames(base,"S_JUMP",1) || !NativeFrames(base,"S_FALLDN",1)
        || !NativeFrames(base,"T_JUMP_2_STAND",15) || !NativeFrames(base,"T_FALLDN_2_STAND",11)) return LandVariant::None;
    for (const char* name : {"T_JUMP_2_RUNL","T_JUMP_2_MAGRUNL","T_FALLDN_2_RUNL"}) {
        const auto* ani=ProtoAni(base,name);
        if (!ani || ani->aniType!=zMDL_ANI_TYPE_BLEND) return LandVariant::None;
    }
    bool acro=false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* proto=model->modelProtoList[i];
        if (!proto || OwnPrototype(proto) || LandingPrototype(proto) || NamedPrototype(proto,"G2NR_SPRINT_CLIMB") || NamedPrototype(proto,"G2NR_SPRINT_MCLIMB") || NamedPrototype(proto,"G2NR_SPRINT_LCLIMB")
            || NamedPrototype(proto,"G2NR_SPRINT_R3_CLIMB") || NamedPrototype(proto,"G2NR_SPRINT_R3_MCLIMB") || NamedPrototype(proto,"G2NR_SPRINT_R3_LCLIMB")) continue;
        if (NamedPrototype(proto,"HUMANS_ACROBATIC")) {
            if (!NativeFrames(proto,"S_JUMP",1) || !NativeFrames(proto,"T_JUMP_2_RUNL",16)
                || !NativeFrames(proto,"T_FALLDN_2_RUNL",24)) return LandVariant::None;
            acro=true; continue;
        }
        for (int j=0;j<proto->protoAnis.GetNumInList();++j) {
            const auto* ani=proto->protoAnis[j];
            if (ani && (Eq(ani->aniName,"S_JUMP") || Eq(ani->aniName,"S_FALLDN")
                || Eq(ani->aniName,"T_JUMP_2_RUNL") || Eq(ani->aniName,"T_JUMP_2_MAGRUNL")
                || Eq(ani->aniName,"T_FALLDN_2_RUNL") || Eq(ani->aniName,"T_FALLDN_2_STAND"))) return LandVariant::None;
        }
    }
    for (const char* name : {"T_JUMP_2_RUNL","T_JUMP_2_MAGRUNL","T_FALLDN_2_RUNL"}) {
        const int id=model->GetAniIDFromAniName(zSTRING(name));
        if (id<0) return LandVariant::None;
        auto* ani=model->GetAniFromAniID(id);
        if (!ani || !Eq(ani->aniName,name)) return LandVariant::None;
    }
    // Acrobatic flips keep their original native landing and rollover.
    return acro?LandVariant::None:LandVariant::Normal;
}
void SyncLanding(zCModel* model) {
    if (!player || !model || landOverlayFailed) return;
    const auto signature=LandSignature(model);
    if (signature==lastLandSignature) return;
    if (LandingActive(model) || NativeFallBusy(model) || OwnMotionActive(model,false) || WadeBusy(model) || WadeNativeBusy(model)) return;
    const auto variant=DetectLandingVariant(model);
    const bool normal=HasOverlay(*player,LandOverlay) && HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND"));
    const bool acro=HasOverlay(*player,AcroLandOverlay) && HasLandingModel(model,ModeProto("G2NR_SPRINT_ALAND"));
    if ((variant==LandVariant::Normal && normal && !acro) ||
        (variant==LandVariant::Acrobatics && acro && !normal)) { lastLandSignature=signature; return; }
    if (normal || acro || HasOverlay(*player,LandOverlay) || HasOverlay(*player,AcroLandOverlay)) RemoveLanding();
    if (variant==LandVariant::None) { lastLandSignature=LandSignature(player->GetModel()); return; }
    const char* mds=variant==LandVariant::Normal?LandOverlay:AcroLandOverlay;
    const char* name=ModeProto(variant==LandVariant::Normal?"G2NR_SPRINT_LAND":"G2NR_SPRINT_ALAND");
    const bool applied=ApplyOwned(mds);
    if (!applied || !HasOverlay(*player,mds) || !HasLandingModel(player->GetModel(),name)) {
        RemoveLanding(); landOverlayFailed=true; Log("landing overlay unavailable; native landing retained");
    } else { lastLandSignature=LandSignature(player->GetModel()); Log(variant==LandVariant::Normal?"normal landing overlay applied":"acrobatic landing overlay applied"); }
}
// Authored alternate landing MANs. Prepare one sparse overlay for the present
// compatible weapon mode while grounded. The native V6 lookup remains visible
// until a confirmed impact is about to start the alternate on its existing ID.
enum class NativeFallKind { Faith,MagicV6,HardRun,HardStand };
struct NativeFallVariant {
    const char* name; const char* overlay; const char* animation; const char* next;
    int frames; bool magic; NativeFallKind kind;
    G2NRSprint::NativeFallSlot<zCModelPrototype,zCModelAni> slot;
    bool started=false,pending=false; unsigned inStart=0;
};
NativeFallVariant nativeFallVariants[]={
    {"G2NR_SPRINT_FAITH","G2NR_SPRINT_FAITH.MDS","T_FALLDN_2_RUNL","S_RUNL",49,false,NativeFallKind::Faith,{},false,false,0},
    {"G2NR_SPRINT_MFALL","G2NR_SPRINT_MFALL.MDS","T_FALLDN_2_RUNL","S_MAGRUNL",49,true,NativeFallKind::MagicV6,{},false,false,0},
    {"G2NR_SPRINT_MFAITH","G2NR_SPRINT_MFAITH.MDS","T_FALLDN_2_RUNL","S_MAGRUNL",49,true,NativeFallKind::Faith,{},false,false,0},
    {"G2NR_SPRINT_HARD_RUN","G2NR_SPRINT_HARD_RUN.MDS","T_FALLDN_2_RUNL","S_RUNL",57,false,NativeFallKind::HardRun,{},false,false,0},
    {"G2NR_SPRINT_HARD_STAND","G2NR_SPRINT_HARD_STAND.MDS","T_FALLDN_2_STAND","",68,false,NativeFallKind::HardStand,{},false,false,0}
};
bool VariantPresent(zCModel* model,const NativeFallVariant& variant) {
    if(!model||!variant.slot.proto)return false;
    for(int i=1;i<model->modelProtoList.GetNumInList();++i)if(model->modelProtoList[i]==variant.slot.proto)return true;
    return false;
}
bool NativeVariantActive(zCModel* model,const NativeFallVariant& variant) {
    return VariantPresent(model,variant)&&variant.slot.ani&&model->IsAniActive(variant.slot.ani);
}
void FinishNativeFallVariants(zCModel* model) {
    if(!model||!player||model!=player->GetModel())return;
    for(auto& v:nativeFallVariants) {
        if(!VariantPresent(model,v)||!v.slot.armed||v.pending||v.inStart||NativeVariantActive(model,v))continue;
        if(!v.slot.set(false))v.slot.failed=true;
        if(v.started){char msg[140]{};std::snprintf(msg,sizeof(msg),"native variant finished: %s",v.name);Log(msg);}
        v.started=false;
    }
}
void RemoveNativeFallVariants() {
    if(!player||!player->GetHomeWorld())return;
    for(auto& v:nativeFallVariants) {
        auto* model=player->GetModel();
        if(!HasOverlay(*player,v.overlay)&&!HasLandingModel(model,v.name))continue;
        // Overlay removal expects a populated prototype; retain the exact
        // object for active/native cached references until process exit.
        const bool wasArmed=v.slot.armed;
        if(v.slot.proto&&!v.slot.set(true)){v.slot.failed=true;continue;}
        const bool removed=RemoveOwned(v.overlay);
        if(!removed||VariantPresent(player->GetModel(),v)||HasOverlay(*player,v.overlay)){
            if(v.slot.proto)v.slot.set(wasArmed);
            v.slot.failed=true;
            Log("native fall variant removal rejected; original visibility retained");continue;
        }
        v.started=false;v.pending=false;v.inStart=0;
    }
}
void PrepareNativeFallVariant(zCModel* model,NativeFallVariant& v) {
    if(!model||!player||v.slot.failed||VariantPresent(model,v)||HasOverlay(*player,v.overlay))return;
    auto* root=model->modelProtoList[0];
    auto* base=ProtoAni(root,v.animation);
    const bool stand=v.kind==NativeFallKind::HardStand;
    if(!base||base->aniID<0||(stand?!NativeFrames(root,v.animation,11):base->aniType!=zMDL_ANI_TYPE_BLEND))return;
    const int id=base->aniID;auto* prior=model->GetAniFromAniID(id);
    const zCModelAni* expected=stand?base:nullptr;
    if(!stand)for(int i=1;i<model->modelProtoList.GetNumInList();++i){auto* proto=model->modelProtoList[i];if(NamedPrototype(proto,"G2NR_SPRINT_FALL"))expected=ProtoAni(proto,v.animation);}
    if(!prior||prior!=expected||prior->numFrames!=(stand?11:49)||std::fabs(prior->fpsRate-(stand?25.f:50.f))>.01f||!Eq(prior->nextAniName,stand?"":"S_RUNL"))return;
    if(v.slot.proto&&!v.slot.set(true)){v.slot.failed=true;return;}
    if(!ApplyOwned(v.overlay)){if(v.slot.proto)v.slot.set(false);v.slot.failed=true;Log("native variant apply rejected; own slot hidden");return;}
    model=player->GetModel();zCModelPrototype* proto=nullptr;
    for(int i=1;i<model->modelProtoList.GetNumInList();++i)
        if(NamedPrototype(model->modelProtoList[i],v.name))proto=model->modelProtoList[i];
    auto* ani=const_cast<zCModelAni*>(ProtoAni(proto,v.animation));
    if(!ani||ani->aniID!=id||ani->aniType!=zMDL_ANI_TYPE_NORMAL||ani->numFrames!=v.frames||
       ani->numNodes!=34||ani->layer!=prior->layer||ani->aniFlags.flagFly!=prior->aniFlags.flagFly||
       ani->aniFlags.flagVobPos!=prior->aniFlags.flagVobPos||std::fabs(ani->fpsRate-50.f)>.01f||
       !Eq(ani->nextAniName,v.next)||!v.slot.bind(proto,ani,id)||!v.slot.set(false)||
       model->GetAniFromAniID(id)!=prior){
        v.slot.failed=true;if(v.slot.proto)v.slot.set(true);
        if(!RemoveOwned(v.overlay)&&v.slot.proto)v.slot.set(false);
        Log("native fall variant preload mismatch; V6 retained");return;
    }
    char msg[140]{};std::snprintf(msg,sizeof(msg),"native variant prepared (hidden slot): %s",v.name);Log(msg);
}
bool FallPreparationIdle(zCModel* model) {
    if(!model||!player||!MovementSafe()||NativeFallBusy(model)||LandingActive(model)||OwnMotionActive(model,false)||ForwardHeld())return false;
    auto* ai=player->GetAnictrl();const int body=player->GetBodyState()&BS_ONLY_STATE;
    if(!ai||body!=BS_STAND||ai->waterLevel!=0||ai->aboveFloor < -12.f||ai->aboveFloor >12.f)return false;
    const auto* active=ai->GetLayerAni(1);
    return !active||!active->protoAni||Eq(active->protoAni->aniName,"S_RUN")||Eq(active->protoAni->aniName,"S_MAGRUN")||Eq(active->protoAni->aniName,"S_STAND");
}
void SyncNativeFallVariants(zCModel* model,bool /*weaponMode*/) {
    if(!model||gaitR3||!state.enabled||!FallPreparationIdle(model)||!Compatible(model)||ConflictingRunOverlay(model))return;
    // Preload all five sparse variants at one neutral boundary. Rune draw/
    // sheathe never removes or applies a fall overlay.
    for(auto& v:nativeFallVariants)PrepareNativeFallVariant(player->GetModel(),v);
}
NativeFallVariant* NativeFallVariantFor(zCModel* model,zCModelAni* ani) {
    for(auto& v:nativeFallVariants)if(VariantPresent(model,v)&&v.slot.ani==ani&&v.slot.armed)return &v;
    return nullptr;
}
zCModelAni* ArmNativeFall(zCModel* model,zCModelAni* original,bool magic,NativeFallKind kind) {
    for(auto& v:nativeFallVariants){
        if(v.magic!=magic||v.kind!=kind||v.slot.failed||!VariantPresent(model,v)||!v.slot.ani||
           v.slot.armed||model->GetAniFromAniID(v.slot.id)!=original)continue;
        bool busy=false;
        for(auto& other:nativeFallVariants)if(VariantPresent(model,other)&&G2NRSprint::nativeFallSlotConflicts(v.slot,other.slot))busy=true;
        if(busy)continue;
        // The prototype already owns this existing ID and is pinned. No
        // startup graph changes; flip just its own one sparse entry now.
        if(!v.slot.set(true)||model->GetAniFromAniID(v.slot.id)!=v.slot.ani){
            v.slot.set(false);v.slot.failed=true;return original;
        }
        v.pending=true;return v.slot.ani;
    }
    return original;
}
// Only override existing native T_FALLDN_2_RUNL. ZModelProtoExtender
// takes a different (global array insertion) branch for new animation IDs;
// avoid that completely, and keep the already tested LAND overlay unchanged.
// A single mode-specific fall overlay is active at a time; the mode may
// change only on safe ground, never during a running landing or in flight.
void SyncFall(zCModel* model) {
    if (!player || !model || LandingActive(model) || NativeFallBusy(model) || OwnMotionActive(model,false) || WadeBusy(model) || WadeNativeBusy(model)) return;
    if (fallOverlayFailed || landOverlayFailed || !HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND"))) { RemoveFall(); return; }
    if(!gaitR3){
        // Keep the normal V6 as the sole visible moving-fall fallback; both
        // magic alternatives live in pinned sparse slots, normally hidden.
        if(HasOverlay(*player,FallOverlay)&&HasLandingModel(model,"G2NR_SPRINT_FALL")){
            SyncNativeFallVariants(model,false);return;
        }
        if(!FallPreparationIdle(model))return;
        if(DetectLandingVariant(model)!=LandVariant::Normal)return;
        RemoveFall();
        model=player->GetModel();
        if(!model||HasOverlay(*player,FallOverlay)||HasLandingModel(model,"G2NR_SPRINT_FALL"))return;
        const bool applied=ApplyOwned(FallOverlay);model=player->GetModel();
        if(!applied||!HasOverlay(*player,FallOverlay)||!HasLandingModel(model,"G2NR_SPRINT_FALL")){
            RemoveFall();fallOverlayFailed=true;Log("fall overlay unavailable; native fallback");return;
        }
        Log("native-ID fall overlay applied (persistent normal base)");
        SyncNativeFallVariants(model,false);return;
    }
    const bool mag=player->GetWeaponMode()==NPC_WEAPON_MAG;
    const char* desired=mag?MagFallOverlay:FallOverlay;
    const char* desiredName=ModeProto(mag?"G2NR_SPRINT_MFALL":"G2NR_SPRINT_FALL");
    const char* other=mag?FallOverlay:MagFallOverlay;
    const char* otherName=ModeProto(mag?"G2NR_SPRINT_FALL":"G2NR_SPRINT_MFALL");
    if (HasOverlay(*player,desired) && HasLandingModel(model,desiredName)
        && !HasOverlay(*player,other) && !HasLandingModel(model,otherName)) { SyncNativeFallVariants(model,mag); return; }
    if (DetectLandingVariant(model)!=LandVariant::Normal) { RemoveFall(); return; }
    RemoveFall();
    model=player->GetModel();
    if (!model || HasOverlay(*player,other) || HasLandingModel(model,otherName)
        || HasOverlay(*player,desired) || HasLandingModel(model,desiredName)) {
        fallOverlayFailed=true;Log("fall overlay removal failed; native fallback");return;
    }
    const bool applied=ApplyOwned(desired);
    model=player->GetModel();
    if (!applied || !HasOverlay(*player,desired) || !HasLandingModel(model,desiredName)) {
        RemoveFall();fallOverlayFailed=true;Log("fall overlay unavailable; native fallback");
    } else { Log(mag?"native-ID fall overlay applied (magic)":"native-ID fall overlay applied (normal)"); SyncNativeFallVariants(model,mag); }
}
bool Compatible(zCModel* model) { return !pinRejected && RootAllowed(model); }
// Timed potion overlays are visible in the model prototype stack even
// when not present in the ordinary activeOverlays string array. Match the
// native name AND authoritative graph shape, not elapsed time or item names.
bool NativePotionPrototype(const zCModelPrototype* proto) {
    if (!NamedPrototype(proto,"HUMANS_SPRINT")) return false;
    const auto* run=ProtoAni(proto,"S_RUNL");
    const auto* start=ProtoAni(proto,"T_RUN_2_RUNL");
    const auto* stop=ProtoAni(proto,"T_RUNL_2_RUN");
    return NativeFrames(proto,"S_RUNL",13) && NativeFrames(proto,"T_RUN_2_RUNL",5)
        && NativeFrames(proto,"T_RUNL_2_RUN",8) && run && start && stop
        && Eq(run->nextAniName,"S_RUNL") && Eq(start->nextAniName,"S_RUNL") && Eq(stop->nextAniName,"S_RUN");
}
bool PotionActive(zCModel* model) {
    if (!Compatible(model)) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NativePotionPrototype(model->modelProtoList[i])) return true;
    return false;
}
bool AnyLandOwned(zCModel* model) {
    if (!model) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        for (auto* name:OwnedNames)
            if (std::strcmp(name,WadeProto)!=0 && NamedPrototype(model->modelProtoList[i],name)) return true;
    return false;
}
bool ConflictingRunOverlay(zCModel* model) {
    if (!model) return true;
    // Leave another active run override (speed potion, injured gait or other sprint mod) alone.
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* proto=model->modelProtoList[i];
        if (!proto || OwnPrototype(proto) || LandingPrototype(proto) || NamedPrototype(proto,"G2NR_SPRINT_CLIMB") || NamedPrototype(proto,"G2NR_SPRINT_MCLIMB") || NamedPrototype(proto,"G2NR_SPRINT_LCLIMB")
            || NamedPrototype(proto,"G2NR_SPRINT_R3_CLIMB") || NamedPrototype(proto,"G2NR_SPRINT_R3_MCLIMB") || NamedPrototype(proto,"G2NR_SPRINT_R3_LCLIMB")) continue;
        if (gaitR3 && NativePotionPrototype(proto)) continue;
        for (int j=0;j<proto->protoAnis.GetNumInList();++j) {
            const auto* ani=proto->protoAnis[j];
            if (ani && (Eq(ani->aniName,"S_RUNL") || Eq(ani->aniName,"T_RUN_2_RUNL")
                || Eq(ani->aniName,"T_RUNL_2_RUN") || Eq(ani->aniName,"T_RUNR_2_RUN") || Eq(ani->aniName,"S_MAGRUNL")
                || Eq(ani->aniName,"T_MAGRUN_2_MAGRUNL") || Eq(ani->aniName,"T_MAGRUNL_2_MAGRUN") || Eq(ani->aniName,"T_MAGRUNR_2_MAGRUN"))) return true;
        }
    }
    return false;
}
bool Context() {
    if (shuttingDown || changingWorld || state.saving || !ogame || !player || !player->GetHomeWorld()
        || player->GetHomeWorld()!=ogame->GetWorld() || ogame->inLoadSaveGame || ogame->loadNextLevel
        || ogame->IsOnPause() || !ogame->GetShowPlayerStatus() || zCMenu::GetActive() || !Focus()
        || player->IsDead() || player->IsUnconscious() || player->inventory2.IsOpen()
        || player->IsInGlobalCutscene() || !oCInformationManager::GetInformationManager().HasFinished()) return false;
    for (auto* node=oCItemContainer::contList.GetNextInList();node;node=node->GetNextInList()) {
        auto* container=node->GetData(); if (container && container->IsOpen()) return false;
    }
    return true;
}
bool MovementSafe() {
    if (!Context() || player->GetInteractMob() || player->interactItem) return false;
    const int mode=player->GetWeaponMode();
    // Readied magic has its own native locomotion names. Physical weapons remain excluded.
    if (mode!=NPC_WEAPON_NONE && mode!=NPC_WEAPON_MAG) return false;
    if (mode==NPC_WEAPON_NONE && (player->GetLeftHand() || player->GetRightHand())) return false;
    auto* ai=player->GetAnictrl();
    if (!ai) return false;
    const int bs=player->GetBodyState();
    if (bs & BS_MOD_ACTIVE) return false;
    const int body=bs & BS_ONLY_STATE;
    const auto action=ai->GetActionMode();
    if (ai->walkmode!=ANI_WALKMODE_RUN || action>=ANI_ACTION_WATERWALK
        || ai->aboveFloor>50.0f) return false;
    return body==BS_STAND || body==BS_RUN || body==BS_SPRINT;
}
// C3 is loaded at a neutral grounded boundary and retained exactly like the
// other owned overlays. Its two slots correspond to EXISTING engine IDs.
// A null slot is native's normal lookup fallthrough to lower prototypes.
// Never alter the base prototype, its reverse alias, or any other NPC.
struct ClimbBinding {
    zCModelPrototype* proto=nullptr;
    zCModelAni* pull=nullptr;
    zCModelAni* exit=nullptr;
    int pullID=-1,exitID=-1;
    bool failed=false,loggedExit=false;
    int lastDecision=-1;
    G2NRSprint::ClimbExitGate exitGate;
    bool loggedNativeMismatch=false;
} climb;
const char* ClimbOverlay="G2NR_SPRINT_CLIMB.MDS";
const char* ClimbProto="G2NR_SPRINT_CLIMB";
bool ClimbPresent(zCModel* model) {
    if (!model || !climb.proto) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (model->modelProtoList[i]==climb.proto) return true;
    return false;
}
bool HighClimbBusy(zCModel* model) {
    return ClimbPresent(model) && ((climb.pull && model->IsAniActive(climb.pull))
        || (climb.exit && model->IsAniActive(climb.exit)));
}
bool ClimbSlot(int id,zCModelAni* ani,bool visible) {
    if (!climb.proto || !ani || id<0 || id>=climb.proto->protoAnis.GetNumInList()) return false;
    return G2NRSprint::SetOwnedSlot(climb.proto->protoAnis[id],ani,visible);
}
void RestoreClimbSlots() {
    if (climb.proto) {
        if (!ClimbSlot(climb.pullID,climb.pull,true) || !ClimbSlot(climb.exitID,climb.exit,true)) climb.failed=true;
    }
}
void RemoveClimb() {
    if (!player || !player->GetHomeWorld()) return;
    if (ClimbPresent(player->GetModel()) || HasOverlay(*player,ClimbOverlay)) {
        // Restore the owned table before native removal; lifetime pin remains.
        RestoreClimbSlots(); RemoveOwned(ClimbOverlay);
    }
}
void SyncClimb(zCModel* model) {
    if (!model || !player || climb.failed || !MotionEnabled() || !MovementSafe()
        || player->GetWeaponMode()!=NPC_WEAPON_NONE || !Compatible(model)
        || !ModelHasOwn(model) || ClimbPresent(model) || HasOverlay(*player,ClimbOverlay)
        || OwnMotionActive(model,false) || LandingActive(model) || WadeBusy(model) || WadeNativeBusy(model)) return;
    auto* root=model->modelProtoList[0];
    auto* native=ProtoAni(root,"T_HANG_2_STAND");
    auto* hang=ProtoAni(root,"S_HANG");
    const bool nativeOK=NativeFrames(root,"T_HANG_2_STAND",26) && NativeFrames(root,"S_HANG",1)
        && native && native->aniFlags.flagFly && native->aniFlags.flagVobPos;
    const bool lookupOK=native && model->GetAniFromAniID(native->aniID)==native && !ConflictingRunOverlay(model);
    if (!nativeOK || !lookupOK) {
        if (!climb.loggedNativeMismatch) {
            climb.loggedNativeMismatch=true;char msg[180]{};
            std::snprintf(msg,sizeof(msg),"C5 preload skipped: nativeOK=%d lookupOK=%d pullFrames=%d pullFPS=%.1f hangFrames=%d hangFPS=%.1f flagsFly=%d flagsM=%d",nativeOK,lookupOK,native?native->numFrames:-1,native?native->fpsRate:0.f,hang?hang->numFrames:-1,hang?hang->fpsRate:0.f,native?native->aniFlags.flagFly:0,native?native->aniFlags.flagVobPos:0);Log(msg);
        }
        return;
    }
    RestoreClimbSlots();
    if (climb.failed) return;
    if (!ApplyOwned(ClimbOverlay)) { climb.failed=true; RemoveClimb(); Log("C3 preload failed; native climb retained");return; }
    model=player->GetModel();zCModelPrototype* owned=nullptr;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NamedPrototype(model->modelProtoList[i],ClimbProto)) owned=model->modelProtoList[i];
    if (!owned || (climb.proto && climb.proto!=owned)) {climb.failed=true;RemoveClimb();return;}
    auto* pull=const_cast<zCModelAni*>(ProtoAni(owned,"T_HANG_2_STAND"));
    auto* exit=const_cast<zCModelAni*>(ProtoAni(owned,"T_RUN_2_RUNL"));
    if (!pull || !exit || pull->aniID!=native->aniID || pull->numFrames!=62 || exit->numFrames!=(gaitR3?65:35)
        || !pull->aniFlags.flagFly || exit->aniFlags.flagFly || !pull->aniFlags.flagVobPos || !exit->aniFlags.flagVobPos
        || std::fabs(pull->fpsRate-50.f)>.01f || std::fabs(exit->fpsRate-50.f)>.01f
        || !Eq(exit->nextAniName,"S_RUNL") || pull->aniID<0 || exit->aniID<0
        || pull->aniID>=owned->protoAnis.GetNumInList() || exit->aniID>=owned->protoAnis.GetNumInList()
        || owned->protoAnis[pull->aniID]!=pull || owned->protoAnis[exit->aniID]!=exit) {
        climb.failed=true;RemoveOwned(ClimbOverlay);Log("C3 asset validation failed; native climb retained");return;
    }
    climb.proto=owned;climb.pull=pull;climb.exit=exit;climb.pullID=pull->aniID;climb.exitID=exit->aniID;
    if (!ClimbSlot(climb.pullID,pull,false) || !ClimbSlot(climb.exitID,exit,false)) {
        climb.failed=true;RemoveClimb();return;
    }
    Log("C3 native-ID overlay prepared; native lookup retained");
}


// M2 has its own pinned, sparse prototype with two EXISTING IDs. Keep the
// approved C5 overlay independent: both may own the T_RUN_2_RUNL ID but
// at most one is visible. No base or foreign animation table is modified.
ClimbBinding mid;
const char* MidOverlay="G2NR_SPRINT_MCLIMB.MDS";
const char* MidProto="G2NR_SPRINT_MCLIMB";
constexpr char MidPull[]="T_JUMPUPMID_2_STAND";
bool midArmed=false,midLoggedPull=false;
bool MidPresent(zCModel* model) {
    if (!model || !mid.proto) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (model->modelProtoList[i]==mid.proto) return true;
    return false;
}
bool MidBusy(zCModel* model) {
    return MidPresent(model) && (midArmed || model->IsAniActive(mid.pull) || model->IsAniActive(mid.exit));
}
bool LowBusy(zCModel* model);
bool ClimbBusy(zCModel* model) { return HighClimbBusy(model)||MidBusy(model)||LowBusy(model); }
bool MidSlot(int id,zCModelAni* ani,bool visible) {
    if (!mid.proto || !ani || id<0 || id>=mid.proto->protoAnis.GetNumInList()) return false;
    return G2NRSprint::SetOwnedSlot(mid.proto->protoAnis[id],ani,visible);
}
void RestoreMidSlots() {
    if (mid.proto && (!MidSlot(mid.pullID,mid.pull,true) || !MidSlot(mid.exitID,mid.exit,true))) mid.failed=true;
}
void RemoveMidClimb() {
    midArmed=false;midLoggedPull=false;mid.loggedExit=false;mid.lastDecision=-1;mid.exitGate.reset();
    if (!player || !player->GetHomeWorld()) return;
    if (MidPresent(player->GetModel()) || HasOverlay(*player,MidOverlay)) {
        RestoreMidSlots();RemoveOwned(MidOverlay);
    }
}
void SyncMidClimb(zCModel* model) {
    if (!model || !player || mid.failed || !MotionEnabled() || !MovementSafe()
        || player->GetWeaponMode()!=NPC_WEAPON_NONE || !Compatible(model)
        || !ModelHasOwn(model) || MidPresent(model) || HasOverlay(*player,MidOverlay)
        || ClimbBusy(model) || OwnMotionActive(model,false) || LandingActive(model)
        || WadeBusy(model) || WadeNativeBusy(model)) return;
    auto* root=model->modelProtoList[0];
    const auto* native=ProtoAni(root,MidPull);
    const auto* nativeExit=ProtoAni(root,"T_RUN_2_RUNL");
    const bool nativeOK=NativeFrames(root,MidPull,21) && NativeFrames(root,"S_JUMPUPMID",4)
        && NativeFrames(root,"T_STAND_2_JUMPUPMID",9)
        && native && nativeExit && native->aniFlags.flagFly && native->aniFlags.flagVobPos;
    const bool lookupOK=native && model->GetAniFromAniID(native->aniID)==native && !ConflictingRunOverlay(model);
    if (!nativeOK || !lookupOK) {
        if (!mid.loggedNativeMismatch) {
            mid.loggedNativeMismatch=true;Log("M2 preload skipped: incompatible native mid climb graph");
        }
        return;
    }
    RestoreMidSlots();
    if (mid.failed) return;
    if (!ApplyOwned(MidOverlay)) {mid.failed=true;RemoveMidClimb();Log("M2 preload failed; native mid climb retained");return;}
    model=player->GetModel();zCModelPrototype* owned=nullptr;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NamedPrototype(model->modelProtoList[i],MidProto)) owned=model->modelProtoList[i];
    if (!owned || (mid.proto && mid.proto!=owned)) {mid.failed=true;RemoveMidClimb();return;}
    auto* pull=const_cast<zCModelAni*>(ProtoAni(owned,MidPull));
    auto* exit=const_cast<zCModelAni*>(ProtoAni(owned,"T_RUN_2_RUNL"));
    if (!pull || !exit || pull->aniID!=native->aniID || exit->aniID!=nativeExit->aniID || pull->numFrames!=41 || exit->numFrames!=(gaitR3?50:20)
        || !pull->aniFlags.flagFly || exit->aniFlags.flagFly || !pull->aniFlags.flagVobPos || !exit->aniFlags.flagVobPos
        || std::fabs(pull->fpsRate-50.f)>.01f || std::fabs(exit->fpsRate-50.f)>.01f
        || !Eq(exit->nextAniName,"S_RUNL") || pull->aniID<0 || exit->aniID<0
        || pull->aniID>=owned->protoAnis.GetNumInList() || exit->aniID>=owned->protoAnis.GetNumInList()
        || owned->protoAnis[pull->aniID]!=pull || owned->protoAnis[exit->aniID]!=exit) {
        mid.failed=true;RemoveOwned(MidOverlay);Log("M2 asset validation failed; native mid climb retained");return;
    }
    mid.proto=owned;mid.pull=pull;mid.exit=exit;mid.pullID=pull->aniID;mid.exitID=exit->aniID;
    if (!MidSlot(mid.pullID,pull,false) || !MidSlot(mid.exitID,exit,false)) {
        mid.failed=true;RemoveMidClimb();return;
    }
    Log("M2 native-ID overlay prepared; native lookup retained");
}

// L2 uses a third independent pinned overlay; the pull and exit slots
// stay hidden until the actual native low precursor and collision gate.
// Existing IDs only, and the 0.32 s native low root travel is unchanged.
ClimbBinding low;
const char* LowOverlay="G2NR_SPRINT_LCLIMB.MDS";
const char* LowProto="G2NR_SPRINT_LCLIMB";
constexpr char LowPull[]="T_JUMPUPLOW_2_STAND";
bool lowArmed=false,lowLoggedPull=false;
bool LowPresent(zCModel* model) {
    if (!model || !low.proto) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (model->modelProtoList[i]==low.proto) return true;
    return false;
}
bool LowBusy(zCModel* model) {
    return LowPresent(model) && (lowArmed || model->IsAniActive(low.pull) || model->IsAniActive(low.exit));
}
bool LowSlot(int id,zCModelAni* ani,bool visible) {
    if (!low.proto || !ani || id<0 || id>=low.proto->protoAnis.GetNumInList()) return false;
    return G2NRSprint::SetOwnedSlot(low.proto->protoAnis[id],ani,visible);
}
void RestoreLowSlots() {
    if (low.proto && (!LowSlot(low.pullID,low.pull,true) || !LowSlot(low.exitID,low.exit,true))) low.failed=true;
}
void RemoveLowClimb() {
    lowArmed=false;lowLoggedPull=false;low.loggedExit=false;low.lastDecision=-1;low.exitGate.reset();
    if (!player || !player->GetHomeWorld()) return;
    if (LowPresent(player->GetModel()) || HasOverlay(*player,LowOverlay)) {
        RestoreLowSlots();RemoveOwned(LowOverlay);
    }
}
void SyncLowClimb(zCModel* model) {
    if (!model || !player || low.failed || !MotionEnabled() || !MovementSafe()
        || player->GetWeaponMode()!=NPC_WEAPON_NONE || !Compatible(model)
        || !ModelHasOwn(model) || LowPresent(model) || HasOverlay(*player,LowOverlay)
        || ClimbBusy(model) || OwnMotionActive(model,false) || LandingActive(model)
        || WadeBusy(model) || WadeNativeBusy(model)) return;
    auto* root=model->modelProtoList[0];
    const auto* native=ProtoAni(root,LowPull);
    const auto* nativeExit=ProtoAni(root,"T_RUN_2_RUNL");
    const auto* precursor=ProtoAni(root,"S_JUMPUPLOW");
    const auto* entry=ProtoAni(root,"T_STAND_2_JUMPUPLOW");
    const auto* left=ProtoAni(root,"T_RUNL_2_JUMPUPLOW");
    const auto* right=ProtoAni(root,"T_RUNR_2_JUMPUPLOW");
    const bool nativeOK=NativeFrames(root,LowPull,9) && NativeFrames(root,"S_JUMPUPLOW",6)
        && NativeFrames(root,"T_STAND_2_JUMPUPLOW",4)
        && native && nativeExit && native->aniFlags.flagFly && native->aniFlags.flagVobPos
        && precursor && Eq(precursor->nextAniName,LowPull) && precursor->aniFlags.flagFly && precursor->aniFlags.flagVobPos
        && entry && Eq(entry->nextAniName,"S_JUMPUPLOW") && left && right
        && Eq(left->nextAniName,LowPull) && Eq(right->nextAniName,LowPull);
    const bool lookupOK=native && model->GetAniFromAniID(native->aniID)==native && !ConflictingRunOverlay(model);
    if (!nativeOK || !lookupOK) {
        if (!low.loggedNativeMismatch) {
            low.loggedNativeMismatch=true;Log("L2 preload skipped: incompatible native low climb graph");
        }
        return;
    }
    RestoreLowSlots();
    if (low.failed) return;
    if (!ApplyOwned(LowOverlay)) {low.failed=true;RemoveLowClimb();Log("L2 preload failed; native low climb retained");return;}
    model=player->GetModel();zCModelPrototype* owned=nullptr;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NamedPrototype(model->modelProtoList[i],LowProto)) owned=model->modelProtoList[i];
    if (!owned || (low.proto && low.proto!=owned)) {low.failed=true;RemoveLowClimb();return;}
    auto* pull=const_cast<zCModelAni*>(ProtoAni(owned,LowPull));
    auto* exit=const_cast<zCModelAni*>(ProtoAni(owned,"T_RUN_2_RUNL"));
    if (!pull || !exit || pull->aniID!=native->aniID || exit->aniID!=nativeExit->aniID || pull->numFrames!=17 || exit->numFrames!=(gaitR3?48:18)
        || !pull->aniFlags.flagFly || exit->aniFlags.flagFly || !pull->aniFlags.flagVobPos || !exit->aniFlags.flagVobPos
        || std::fabs(pull->fpsRate-50.f)>.01f || std::fabs(exit->fpsRate-50.f)>.01f
        || !Eq(exit->nextAniName,"S_RUNL") || pull->aniID<0 || exit->aniID<0
        || pull->aniID>=owned->protoAnis.GetNumInList() || exit->aniID>=owned->protoAnis.GetNumInList()
        || owned->protoAnis[pull->aniID]!=pull || owned->protoAnis[exit->aniID]!=exit) {
        low.failed=true;RemoveOwned(LowOverlay);Log("L2 asset validation failed; native low climb retained");return;
    }
    low.proto=owned;low.pull=pull;low.exit=exit;low.pullID=pull->aniID;low.exitID=exit->aniID;
    if (!LowSlot(low.pullID,pull,false) || !LowSlot(low.exitID,exit,false)) {
        low.failed=true;RemoveLowClimb();return;
    }
    Log("L2 native-ID overlay prepared; native lookup retained");
}

// Dedicated forward-waterwalk overlay kept across the whole Y session.
// Applying/removing model overlays stops every ordinary animation channel,
// so never add/remove repeatedly at a water boundary or during an active
// water/land transition. All three names already exist in the native graph.
bool WadeModel(zCModel* model) { return HasLandingModel(model,WadeProto); }
bool WadeBusy(zCModel* model) {
    if (!model) return false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* proto=model->modelProtoList[i];
        if (!NamedPrototype(proto,WadeProto)) continue;
        for (auto* name : WadeNames) {
            const auto* ani=ProtoAni(proto,name);
            if (ani && model->IsAniActive(const_cast<zCModelAni*>(ani))) return true;
        }
    }
    return false;
}
bool WadeNativeBusy(zCModel* model) {
    if (!model) return false;
    for (const char* name : {"S_WALKWL","S_WALKWBL","S_WALKWR","S_WALKWBR",
        "T_WALK_2_WALKWL","T_WALKWL_2_WALK","T_WALKWR_2_WALK",
        "T_WALK_2_WALKWBL","T_WALKWBL_2_WALK","T_WALKWSTRAFEL","T_WALKWSTRAFER",
        "T_WALKWTURNL","T_WALKWTURNR","T_RUNL_2_WALKWL","T_WALKWL_2_RUNL",
        "T_WALKL_2_WALKWL","T_WALKWL_2_WALKL","T_SNEAKL_2_WALKWL","T_WALKWL_2_SNEAKL",
        "T_SWIMF_2_WALKWL","T_WALKWL_2_SWIMF","T_SWIMB_2_WALKWBL","T_WALKWBL_2_SWIMB"})
        if (ActiveByName(model,name)) return true;
    return false;
}
bool WadeBoundary(zCModel* model) {
    if (!player || !model || !Context() || player->GetInteractMob() || player->interactItem) return false;
    auto* ai=player->GetAnictrl();
    const int bs=player->GetBodyState(),body=bs & BS_ONLY_STATE;
    if (!ai || (bs & BS_MOD_ACTIVE) || body==BS_JUMP || body==BS_FALL
        || body==BS_SWIM || body==BS_DIVE || ai->GetActionMode()>=ANI_ACTION_SWIM
        || (ai->aboveFloor>50.0f && ai->GetActionMode()!=ANI_ACTION_WATERWALK)) return false;
    const int action=ai->GetActionMode();
    const bool neutralBody=body==(BS_STAND & BS_ONLY_STATE) || body==(BS_RUN & BS_ONLY_STATE)
        || body==(BS_SPRINT & BS_ONLY_STATE) || body==(BS_WALK & BS_ONLY_STATE)
        || body==(BS_SNEAK & BS_ONLY_STATE);
    const bool neutralAction=action==ANI_ACTION_STAND || action==ANI_ACTION_WALK
        || action==ANI_ACTION_SNEAK || action==ANI_ACTION_RUN || action==ANI_ACTION_WATERWALK;
    if (!neutralBody || !neutralAction) return false;
    return !ClimbBusy(model) && !LandingActive(model) && !OwnMotionActive(model,false) && !WadeBusy(model) && !WadeNativeBusy(model);
}
bool DetectWadeVariantUncached(zCModel* model) {
    if (!Compatible(model)) return false;
    auto* base=model->modelProtoList[0];
    struct Expected { const char* name;const char* next;int frames;float fps; };
    for (const auto& clip : {Expected{"S_WALKWL","S_WALKWL",15,10.f},
            Expected{"T_WALK_2_WALKWL","S_WALKWL",13,25.f},
            Expected{"T_WALKWL_2_WALK","S_WALK",11,24.f}}) {
        const auto* a=ProtoAni(base,clip.name);
        if (!a || a->aniType!=zMDL_ANI_TYPE_NORMAL || a->numFrames!=clip.frames
            || std::fabs(a->fpsRate-clip.fps)>.01f || !Eq(a->nextAniName,clip.next)) return false;
    }
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];
        if (!p || NamedPrototype(p,WadeProto)) continue;
        for (auto* name : WadeNames) if (ProtoAni(p,name)) return false;
    }
    return true;
}
bool DetectWadeVariant(zCModel* model) {
    if (!model) return false;
    const auto sig=LandSignature(model);
    if (sig!=lastWadeSignature) {
        lastWadeAllowed=DetectWadeVariantUncached(model);
        lastWadeSignature=sig;
    }
    return lastWadeAllowed;
}
void RemoveWade() {
    lastWadeSignature=0;lastWadeAllowed=false;
    if (!player || !player->GetHomeWorld()) return;
    if (HasOverlay(*player,WadeOverlay) || WadeModel(player->GetModel())) {
        if (RemoveOwned(WadeOverlay)) Log("wade overlay removed");
    }
}
void SyncWade() {
    if (!player || !player->GetHomeWorld() || !Context()) return;
    auto* model=player->GetModel();
    const bool present=HasOverlay(*player,WadeOverlay) || WadeModel(model);
    if (!state.enabled && !present) return;
    const int mode=player->GetWeaponMode();
    const bool desired=state.enabled && !wadeOverlayFailed && DetectWadeVariant(model);
    const bool canApply=(mode==NPC_WEAPON_NONE || mode==NPC_WEAPON_MAG)
        && (mode!=NPC_WEAPON_NONE || (!player->GetLeftHand() && !player->GetRightHand()));
    if (present) {
        // Do not change overlays while a wade/swim/landing animation is active.
        // If a later potion wins model lookup, leave it alone until neutral.
        if (!desired && WadeBoundary(model)) RemoveWade();
        return;
    }
    if (!desired || !canApply || !WadeBoundary(model)) return;
    const bool applied=ApplyOwned(WadeOverlay);
    if (!applied || !HasOverlay(*player,WadeOverlay) || !WadeModel(player->GetModel())) {
        wadeOverlayFailed=true;RemoveWade();Log("wade overlay unavailable; native fallback");
    } else Log("wade overlay applied");
}
void ClearTurn();
void ClearFall();
void SelectGait(bool fast) {
    if (gaitR3==fast) return;
    ClearTurn();
    ClearFall();
    gaitR3=fast;
    Overlay=fast?"G2NR_SPRINT_R3.MDS":"G2NR_SPRINT.MDS";
    LandOverlay=fast?"G2NR_SPRINT_R3_LAND.MDS":"G2NR_SPRINT_LAND.MDS";
    AcroLandOverlay=fast?"G2NR_SPRINT_R3_ALAND.MDS":"G2NR_SPRINT_ALAND.MDS";
    FallOverlay=fast?"G2NR_SPRINT_R3_FALL.MDS":"G2NR_SPRINT_FALL.MDS";
    MagFallOverlay=fast?"G2NR_SPRINT_R3_MFALL.MDS":"G2NR_SPRINT_MFALL.MDS";
    ClimbOverlay=fast?"G2NR_SPRINT_R3_CLIMB.MDS":"G2NR_SPRINT_CLIMB.MDS";
    ClimbProto=fast?"G2NR_SPRINT_R3_CLIMB":"G2NR_SPRINT_CLIMB";
    MidOverlay=fast?"G2NR_SPRINT_R3_MCLIMB.MDS":"G2NR_SPRINT_MCLIMB.MDS";
    MidProto=fast?"G2NR_SPRINT_R3_MCLIMB":"G2NR_SPRINT_MCLIMB";
    LowOverlay=fast?"G2NR_SPRINT_R3_LCLIMB.MDS":"G2NR_SPRINT_LCLIMB.MDS";
    LowProto=fast?"G2NR_SPRINT_R3_LCLIMB":"G2NR_SPRINT_LCLIMB";
    climb=ClimbBinding{};mid=ClimbBinding{};low=ClimbBinding{};
    midArmed=false;lowArmed=false;
    landOverlayFailed=false;fallOverlayFailed=false;lastLandSignature=0;
    previousLanding=false;previousBraking=false;
    r3TraceBrakeStart=0;r3TraceBrakeModel=nullptr;
    Log(fast?"gait selected: potion R3 (25 km/h)":"gait selected: normal Y R1 Final (18.7 km/h)");
}
void Remove() {
    ClearFall();
    // Never dereference a remembered hero or model after a world transition.
    // Only the exact overlay we own is removed. Native NPC method maintains ani controller IDs.
    if (!player || !player->GetHomeWorld()) return;
    RemoveLowClimb();
    RemoveMidClimb();
    RemoveClimb();
    RemoveLanding();
    if (OwnOverlay(*player) || ModelHasOwn(player->GetModel())) {
        if (RemoveOwned(Overlay)) Log("overlay removed");
    }
}
void RemoveWhenGrounded(const char* reason) {
    if (!player) return;
    auto* model=player->GetModel();
    if (ClimbBusy(model) || LandingActive(model) || NativeFallBusy(model) || BrakingActive(model) || WadeBusy(model) || WadeNativeBusy(model)) return;
    const auto* ai=player->GetAnictrl();
    const int body=player->GetBodyState() & BS_ONLY_STATE;
    if (ai && (body==BS_JUMP || body==BS_FALL ||
        (ai->aboveFloor>50.0f && body!=BS_SWIM && body!=BS_DIVE))) return;
    if (OwnOverlay(*player) || ModelHasOwn(player->GetModel())) {
        char msg[160]{};
        std::snprintf(msg,sizeof(msg),"suspend land: %s body=%d mode=%d action=%d",reason,body,
            player->GetWeaponMode(),ai?ai->GetActionMode():-1);
        Log(msg);
    }
    Remove();
}
void ClearTurn();
void U2StopTrace();
void WaterTraceReset();
void Reset() {
    U2StopTrace();
    WaterTraceReset();
    ClearTurn();
    ClearFall();
    disabledBrakeSince=0;disabledBrakeModel=nullptr;
    previousLanding=false; previousLandingBody=-1; previousBraking=false;
    r3TraceBrakeStart=0;r3TraceBrakeModel=nullptr;
    RemoveWade(); Remove(); SelectGait(false);r3Failed=false; state.reset(); knownHero=nullptr; knownWorld=nullptr; loggedUnsupported=false; landOverlayFailed=false; fallOverlayFailed=false; wadeOverlayFailed=false;
}
void TraceLanding() {
    // Use the same validated animation-ID lookup already used for lifetime
    // management. Only log transitions, never enumerate raw active channels.
    if (!player || !player->GetHomeWorld()) return;
    auto* model=player->GetModel();
    const bool active=LandingActive(model);
    const int body=player->GetBodyState() & BS_ONLY_STATE;
    if (active!=previousLanding || (active && body!=previousLandingBody)) {
        char msg[128]{};
        const auto* ai=player->GetAnictrl();
        std::snprintf(msg,sizeof(msg),"landing %s: body=%d aboveFloor=%.1f",active?"active":"ended",body,ai?static_cast<double>(ai->aboveFloor):-1.0);
        Log(msg);
    }
    previousLanding=active; previousLandingBody=active?body:-1;
    const bool braking=BrakingActive(model);
    if (braking!=previousBraking) {
        Log(braking?"braking active":"braking ended");
        if (braking && gaitR3 && model && Context()) {
            r3TraceBrakeStart=GetTickCount64();r3TraceBrakeModel=model;
            r3TraceBrakePosition=player->GetPositionWorld();
            char msg[128]{};
            std::snprintf(msg,sizeof(msg),"R3 brake begin: W=%d model=%s",ForwardHeld()?1:0,player->GetWeaponMode()==NPC_WEAPON_MAG?"magic":"normal");
            Log(msg);
        } else if (!braking && r3TraceBrakeStart && r3TraceBrakeModel==model && gaitR3) {
            const auto pos=player->GetPositionWorld();
            const auto dx=pos[0]-r3TraceBrakePosition[0],dz=pos[2]-r3TraceBrakePosition[2];
            char msg[144]{};
            std::snprintf(msg,sizeof(msg),"R3 brake end: W=%d elapsed_ms=%llu displacement_cm=%.1f",ForwardHeld()?1:0,
                static_cast<unsigned long long>(GetTickCount64()-r3TraceBrakeStart),std::sqrt(dx*dx+dz*dz));
            Log(msg);r3TraceBrakeStart=0;r3TraceBrakeModel=nullptr;
        }
    }
    if (!gaitR3 || r3TraceBrakeModel!=model) {r3TraceBrakeStart=0;r3TraceBrakeModel=nullptr;}
    previousBraking=braking;
}


/* ZenGin's zCModelNodeInst::CalcBlending (0x57F720) blends quaternion
   weights but not per-node translation. The flat-jump trace shows a
   16.7–24.3 cm discontinuity in BIP01 PELVIS when S_JUMP/J1 starts
   before the take-off channel has faded. Blend only that local translation
   from the same live per-node weights. Never edit root travel, physics,
   prototype samples, other NPCs, or medium/damaging falls. */
zCModel* flatBlendModel=nullptr;
ULONGLONG flatBlendUntil=0;
zCModel* flatPreviousModel=nullptr;
zVEC3 flatPreviousPos;
ULONGLONG flatPreviousAt=0;
bool TakeoffName(const zSTRING& n) {
    return Eq(n,"T_RUNL_2_JUMP")||Eq(n,"T_RUNR_2_JUMP")||
           Eq(n,"T_MAGRUNL_2_JUMP")||Eq(n,"T_MAGRUNR_2_JUMP");
}
bool OrdinaryLandingName(const zSTRING& n) {
    return Eq(n,"T_JUMP_2_RUNL")||Eq(n,"T_JUMP_2_MAGRUNL");
}
bool PelvisSample(zCModelAniActive* active,zVEC3& result,bool lerp) {
    if (!active||!active->protoAni) return false;
    const auto* ani=active->protoAni;
    const int frames=ani->numFrames, nodes=ani->numNodes;
    if (frames<1||frames>512||nodes<1||nodes>34||!ani->aniSampleMatrix||
        ani->nodeIndexList.GetNumInList()<nodes||
        !std::isfinite(active->actFrame)||!std::isfinite(ani->samplePosRangeMin)||
        !std::isfinite(ani->samplePosScaler)||ani->samplePosScaler<0.f) return false;
    int index=-1;
    for (int j=0;j<nodes;++j) if (ani->nodeIndexList[j]==1) {index=j;break;}
    if (index<0) return false;
    const float frame=std::fmin(std::fmax(active->actFrame,0.f),float(frames-1));
    const int lo=static_cast<int>(frame), hi=lo+1<frames?lo+1:lo;
    const float f=lerp?frame-float(lo):0.f;
    const auto& a=ani->aniSampleMatrix[lo*nodes+index];
    const auto& b=ani->aniSampleMatrix[hi*nodes+index];
    for (int j=0;j<3;++j) {
        result[j]=(float(a.position[j])+(float(b.position[j])-float(a.position[j]))*f)*
                  ani->samplePosScaler+ani->samplePosRangeMin;
        if (!std::isfinite(result[j])||std::fabs(result[j])>120.f) return false;
    }
    return true;
}

// T2 is a local visual pose layer, never a movement/controller hook.
// Native AdvanceAnis writes local samples before CalcBlending at 0x57D71C;
// the second call site 0x57F897 can run outside that update. Scope the
// additive pass to the first path, at most once per node per update.
struct TurnState {
    struct Changed { bool valid=false; zCModelNodeInst* identity=nullptr; float raw[3][4]{}, adjusted[3][4]{}; };
    turnt2::State filter;
    turnt2::Channels channels{};
    zCModel* model=nullptr;
    oCNpc* hero=nullptr;
    zCWorld* world=nullptr;
    unsigned long time=0;
    zVEC3 pos;
    bool seen=false, scoped=false, logged=false, magic=false;
    zCModelAni* ani=nullptr;
    double weight=0.;
    std::array<Changed,34> changed{};
};
TurnState turnLayer;
constexpr const char* TurnBones[34]={
    "BIP01","BIP01 PELVIS","BIP01 SPINE","BIP01 SPINE1","BIP01 SPINE2","BIP01 NECK","BIP01 HEAD",
    "ZS_HELMET","BIP01 L CLAVICLE","BIP01 L UPPERARM","BIP01 L FOREARM","BIP01 L HAND","BIP01 L FINGER0",
    "ZS_LEFTHAND","ZS_LEFTARM","BIP01 R CLAVICLE","BIP01 R UPPERARM","BIP01 R FOREARM","BIP01 R HAND",
    "BIP01 R FINGER0","ZS_RIGHTHAND","ZS_CROSSBOW","ZS_LONGSWORD","ZS_SHIELD","ZS_BOW","ZS_SWORD",
    "BIP01 L THIGH","BIP01 L CALF","BIP01 L FOOT","BIP01 L TOE0","BIP01 R THIGH","BIP01 R CALF","BIP01 R FOOT","BIP01 R TOE0"
};
void UndoTurn(zCModel* model) {
    // Don't dereference a remembered pointer after load/model replacement.
    const bool same=model&&player&&turnLayer.model==model&&turnLayer.hero==player
        &&turnLayer.world==player->GetHomeWorld()&&model->nodeList.GetNumInList()==34;
    for (int i=1;i<34;++i) {
        auto& c=turnLayer.changed[i];
        if (!c.valid) continue;
        if (same&&model->nodeList[i]==c.identity) {
            auto* n=model->nodeList[i];
            bool unchanged=true;
            for (int k=0;k<3;++k) for (int j=0;j<4;++j)
                unchanged=unchanged&&n->trafo[k][j]==c.adjusted[k][j];
            // If another animation or plugin already supplied a fresh pose,
            // leave it untouched. Otherwise restore our previous native matrix.
            if (unchanged) for (int k=0;k<3;++k) for (int j=0;j<4;++j) n->trafo[k][j]=c.raw[k][j];
        }
        c.valid=false;
    }
}
void ClearTurn() {
    UndoTurn(player&&player->GetHomeWorld()?player->GetModel():nullptr);
    turnLayer=TurnState{};
}
bool TurnRig(zCModel* model) {
    if (!Compatible(model)||model->nodeList.GetNumInList()!=34) return false;
    for (int j=0;j<34;++j) {
        const auto* node=model->nodeList[j];
        if (!node||!node->protoNode||!Eq(node->protoNode->nodeName,TurnBones[j])) return false;
    }
    return true;
}
zCModelAni* TurnRun(zCModel* model,bool magic) {
    if (!model) return nullptr;
    auto* proto=static_cast<zCModelPrototype*>(nullptr);
    for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (OwnPrototype(model->modelProtoList[i])) {proto=model->modelProtoList[i];break;}
    if (!proto) return nullptr;
    const auto* run=ProtoAni(proto,magic?"S_MAGRUNL":"S_RUNL");
    if (!run||run->numFrames!=RunFrames()||run->numNodes!=34||std::fabs(run->fpsRate-RunFPS())>.01f) return nullptr;
    return const_cast<zCModelAni*>(run);
}
void BeginTurn(zCModel* model) {
    if (!player||model!=player->GetModel()) return;
    UndoTurn(model);
    turnLayer.scoped=false;turnLayer.ani=nullptr;
    auto* ai=player->GetAnictrl();
    const int bs=player->GetBodyState(),body=bs&BS_ONLY_STATE;
    const int mode=player->GetWeaponMode();
    const bool magic=mode==NPC_WEAPON_MAG;
    const bool eligible=MotionEnabled()&&Context()&&ai&&ai->waterLevel==0
        &&(body==BS_RUN||body==BS_SPRINT)&&!(bs&BS_MOD_ACTIVE)
        &&ai->GetActionMode()==ANI_ACTION_RUN&&ai->walkmode==ANI_WALKMODE_RUN
        &&ai->aboveFloor>=-20.f&&ai->aboveFloor<=20.f
        &&(mode==NPC_WEAPON_NONE||magic)&&
        (magic||(!player->GetLeftHand()&&!player->GetRightHand()))&&
        !player->GetInteractMob()&&!player->interactItem&&!ClimbBusy(model)
        &&!LandingActive(model)&&!WadeBusy(model)&&!WadeNativeBusy(model)&&
        ModelHasOwn(model)&&TurnRig(model)&&ztimer;
    auto* run=eligible?TurnRun(model,magic):nullptr;
    auto* active=run?model->GetActiveAni(run):nullptr;
    if (!active||active->protoAni!=run) {
        ClearTurn();return;
    }
    const auto dir=player->GetAtVectorWorld();
    const auto pos=player->GetPositionWorld();
    const double yaw=std::atan2(double(dir[0]),double(dir[2]))*180./3.141592653589793;
    const unsigned long time=ztimer->totalTime;
    const bool same=turnLayer.seen&&turnLayer.model==model&&turnLayer.hero==player&&turnLayer.world==player->GetHomeWorld()
        &&turnLayer.magic==magic;
    if (!same) {
        ClearTurn();turnLayer.seen=true;turnLayer.model=model;turnLayer.hero=player;turnLayer.world=player->GetHomeWorld();
        turnLayer.magic=magic;turnLayer.time=time;turnLayer.pos=pos;
        turnLayer.channels=turnLayer.filter.measure(yaw,.02);
    } else if (time!=turnLayer.time) {
        const double dt=double(time-turnLayer.time)*.001;
        const double dx=double(pos[0])-turnLayer.pos[0],dz=double(pos[2])-turnLayer.pos[2];
        const double dist=std::sqrt(dx*dx+dz*dz);
        turnLayer.time=time;turnLayer.pos=pos;
        if (G2NRSprint::TurnDiscontinuous(dt,dist)) {
            turnLayer.filter.reset();turnLayer.channels={};turnLayer.weight=0.;
            turnLayer.filter.measure(yaw,.02);
        } else {
            turnLayer.channels=turnLayer.filter.measure(yaw,dt);
            const double wanted=ForwardHeld()?G2NRSprint::TurnSpeedWeight(dist/dt,gaitR3):0.;
            turnLayer.weight+=(wanted-turnLayer.weight)*(1.-std::exp(-dt/.08));
            if (turnLayer.weight<.001) turnLayer.weight=0.;
        }
    }
    turnLayer.ani=run;turnLayer.scoped=true;
}
void EndTurn(zCModel* model) {
    if (turnLayer.scoped&&turnLayer.model==model) turnLayer.scoped=false;
}
// U2 diagnostic build: native intent observation only. Neither hook changes
// parameters, return values, physics, rotation, animation IDs or pose.
// G2A 0x69AF5B calls PC_Turnings before 0x69AF7E calls PC_GoForward.
// PC_Turnings calls Turn(0x6AE540), which passes the returned angle to
// zCVob::RotateWorld at 0x6AEA19. A camera yaw alone is not intent.
struct U2TraceState {
    std::ofstream out;
    G2NRSprint::u2diag::History history;
    ULONGLONG until=0,epoch=0;
    std::uint32_t lastGame=0,forwardTime=0;
    bool seen=false,forwardSeen=false,first=true,failed=false,headingSeen=false;
    double lastHeading=0.;
    unsigned capture=0,rows=0,turnCalls=0,forwardCalls=0;
    double turnRequest=0.,turnApplied=0.,turnYaw=0.,intentX=0.,intentZ=0.;
    int turnMode=-1;
};
U2TraceState u2Trace;
bool U2Watching() {
    return u2Trace.until && GetTickCount64()<u2Trace.until && !state.saving && !changingWorld && !shuttingDown;
}
void U2ClearSamples() {
    u2Trace.history.reset();u2Trace.seen=false;u2Trace.forwardSeen=false;
    u2Trace.first=true;u2Trace.headingSeen=false;u2Trace.lastHeading=0.;u2Trace.turnCalls=0;u2Trace.forwardCalls=0;
    u2Trace.turnRequest=0.;u2Trace.turnApplied=0.;u2Trace.turnYaw=0.;u2Trace.turnMode=-1;
    u2Trace.intentX=0.;u2Trace.intentZ=0.;
}
void U2StopTrace() {
    u2Trace.until=0;U2ClearSamples();if(u2Trace.out.is_open())u2Trace.out.flush();
}
void U2StartTrace() {
    if(u2Trace.failed||u2Trace.rows>=60000)return;
    if(!u2Trace.out.is_open()) {
        wchar_t exe[32768]{};const DWORD n=GetModuleFileNameW(nullptr,exe,static_cast<DWORD>(sizeof(exe)/sizeof(exe[0])));
        if(n>0&&n<sizeof(exe)/sizeof(exe[0])) u2Trace.out.open(std::filesystem::path(exe).parent_path()/L"G2NRSprint-U2.csv",std::ios::trunc);
        if(!u2Trace.out){u2Trace.out.clear();u2Trace.out.open("G2NRSprint-U2.csv",std::ios::trunc);}
        if(!u2Trace.out){u2Trace.failed=true;Log("U2 trace file unavailable; gameplay unchanged");return;}
        u2Trace.out.imbue(std::locale::classic());u2Trace.out<<std::fixed<<std::setprecision(6);
        u2Trace.out<<"time_s,vx_m_s,vz_m_s,intent_x,intent_z,phase,mode,w,y,ground,water,blocked,load,stage,foot,capture,game_ms,dt_game_s,velocity_valid,native_forward_calls,forward_fresh,bound_w,strafe,back,heading_deg,turn_calls,turn_request,turn_native_deg,turn_observed_deg,turn_mode,body,action,walkmode,above_floor,ai_state,force_halt,phase_active,root_trans_x,root_trans_z,model_velocity_x,model_velocity_z,time_scale,t2_weight,gait,run_frames,heading_delta_deg,heading_delta_valid,potion_active\n";
        u2Trace.epoch=GetTickCount64();
    }
    U2ClearSamples();++u2Trace.capture;u2Trace.until=GetTickCount64()+25000;
    Log("U2 diagnostic capture started (25 seconds); moves unchanged");
}
bool U2PlayerAI(oCAniCtrl_Human* ai) {
    return U2Watching()&&ai&&player&&ai==player->GetAnictrl()&&ai->vob==player&&player->GetHomeWorld()&&ztimer;
}
float __fastcall U2ObserveTurn(oCAniCtrl_Human*,void*,float,int);
auto U2TurnHook=Union::CreateHook(SIGNATURE_OF(&oCAniCtrl_Human::Turn),&U2ObserveTurn,Union::HookType::Hook_Detours);
float __fastcall U2ObserveTurn(oCAniCtrl_Human* ai,void* edx,float amount,int mode) {
    const bool watch=U2PlayerAI(ai);double before=0.;
    if(watch){const auto dir=player->GetAtVectorWorld();before=G2NRSprint::u2diag::angle(dir[0],dir[2]);}
    const float result=U2TurnHook(ai,edx,amount,mode);
    if(watch&&U2PlayerAI(ai)) {
        const auto dir=player->GetAtVectorWorld();const auto after=G2NRSprint::u2diag::angle(dir[0],dir[2]);
        ++u2Trace.turnCalls;u2Trace.turnMode=mode;
        if(std::isfinite(amount))u2Trace.turnRequest+=amount;
        if(std::isfinite(result))u2Trace.turnApplied+=result;
        u2Trace.turnYaw+=G2NRSprint::u2diag::wrap(after-before);
    }
    return result;
}
void __fastcall U2ObserveForward(oCAniCtrl_Human*,void*);
auto U2ForwardHook=Union::CreateHook(SIGNATURE_OF(&oCAniCtrl_Human::PC_GoForward),&U2ObserveForward,Union::HookType::Hook_Detours);
void __fastcall U2ObserveForward(oCAniCtrl_Human* ai,void* edx) {
    U2ForwardHook(ai,edx);
    if(!U2PlayerAI(ai))return;
    const auto dir=player->GetAtVectorWorld();const double norm=std::hypot(double(dir[0]),double(dir[2]));
    if(!std::isfinite(norm)||norm<.1)return;
    u2Trace.forwardSeen=true;u2Trace.forwardTime=static_cast<std::uint32_t>(ztimer->totalTime);
    u2Trace.intentX=double(dir[0])/norm;u2Trace.intentZ=double(dir[2])/norm;++u2Trace.forwardCalls;
}
struct U2ObservedStage {const char* name="other";const char* foot="";float phase=-1.f;int frames=0;bool active=false;};
U2ObservedStage U2Stage(zCModel* model,bool magic) {
    if(!model||!Compatible(model))return {};
    const char* names[]={magic?"T_MAGRUNL_2_MAGRUN":"T_RUNL_2_RUN",magic?"T_MAGRUNR_2_MAGRUN":"T_RUNR_2_RUN",magic?"T_MAGRUN_2_MAGRUNL":"T_RUN_2_RUNL",magic?"S_MAGRUNL":"S_RUNL"};
    for(int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];if(!OwnPrototype(p))continue;
        for(int j=0;j<4;++j) {
            auto* proto=const_cast<zCModelAni*>(ProtoAni(p,names[j]));if(!proto)continue;
            const auto* active=model->GetActiveAni(proto);
            if(!active||active->protoAni!=proto||active->isFadingOut||!std::isfinite(active->actFrame))continue;
            return {j<2?"brake":j==2?"accel":"run",j==0?"L":j==1?"R":"",active->actFrame,proto->numFrames,true};
        }
    }
    return {};
}
void U2TraceFrame(zCModel* model) {
    if(!u2Trace.until)return;
    if(!U2Watching()||u2Trace.rows>=60000){U2StopTrace();Log("U2 diagnostic capture ended");return;}
    if(!player||!model||model!=player->GetModel()||!player->GetHomeWorld()||!ztimer||!Context())return;
    const auto* ai=player->GetAnictrl();if(!ai||ai->model!=model||ai->vob!=player)return;
    const auto time=static_cast<std::uint32_t>(ztimer->totalTime);
    if(u2Trace.seen&&time==u2Trace.lastGame)return;
    u2Trace.seen=true;u2Trace.lastGame=time;
    const auto pos=player->GetPositionWorld();const auto dir=player->GetAtVectorWorld();
    const auto motion=u2Trace.history.sample(time,pos[0],pos[2]);
    const bool w=zinput&&zinput->GetState(zLOGICKEY_UP)>.5f;
    const bool strafe=zinput&&(zinput->GetState(zLOGICKEY_STRAFELEFT)>.5f||zinput->GetState(zLOGICKEY_STRAFERIGHT)>.5f);
    const bool back=zinput&&zinput->GetState(zLOGICKEY_DOWN)>.5f;
    const bool fresh=G2NRSprint::u2diag::fresh(time,u2Trace.forwardTime,u2Trace.forwardSeen);
    const bool intent=fresh&&w&&!strafe&&!back;
    const double ix=intent?u2Trace.intentX:0.,iz=intent?u2Trace.intentZ:0.;
    const int weapon=player->GetWeaponMode(),bs=player->GetBodyState()&BS_ONLY_STATE;
    const bool magic=weapon==NPC_WEAPON_MAG,free=weapon==NPC_WEAPON_NONE&&!player->GetLeftHand()&&!player->GetRightHand();
    const auto stage=U2Stage(model,magic);
    const bool ground=ai->state==zCAIPlayer::zMV_STATE_STAND&&ai->aboveFloor>=-20.f&&ai->aboveFloor<=20.f;
    const bool headingValid=std::isfinite(dir[0])&&std::isfinite(dir[2])&&std::hypot(double(dir[0]),double(dir[2]))>.1;
    const double heading=headingValid?G2NRSprint::u2diag::angle(dir[0],dir[2]):0.;
    const bool headingDeltaValid=headingValid&&u2Trace.headingSeen&&motion.valid;
    const double headingDelta=headingDeltaValid?G2NRSprint::u2diag::wrap(heading-u2Trace.lastHeading):0.;
    u2Trace.headingSeen=headingValid;u2Trace.lastHeading=heading;
    const bool potion=PotionActive(model);
    const char* gait=stage.active?(gaitR3?"R3":"R1 Final"):"native";
    u2Trace.out<<double(GetTickCount64()-u2Trace.epoch)*.001<<','<<motion.vx<<','<<motion.vz<<','<<ix<<','<<iz<<','<<(stage.name[0]=='r'?stage.phase:-1.f)<<','<<(magic?"rune":free?"free":"other")<<','<<w<<','<<state.enabled<<','<<ground<<','<<(ai->waterLevel!=0)<<','<<int(ai->forceModelHalt)<<','<<u2Trace.first<<','<<stage.name<<','<<stage.foot<<','<<u2Trace.capture<<','<<time<<','<<motion.dt<<','<<motion.valid<<','<<u2Trace.forwardCalls<<','<<fresh<<','<<ForwardHeld()<<','<<strafe<<','<<back<<','<<heading<<','<<u2Trace.turnCalls<<','<<u2Trace.turnRequest<<','<<u2Trace.turnApplied<<','<<u2Trace.turnYaw<<','<<u2Trace.turnMode<<','<<bs<<','<<ai->GetActionMode()<<','<<ai->walkmode<<','<<ai->aboveFloor<<','<<int(ai->state)<<','<<int(ai->forceModelHalt)<<','<<stage.phase<<','<<model->vobTrans[0]<<','<<model->vobTrans[2]<<','<<model->modelVelocity[0]<<','<<model->modelVelocity[2]<<','<<model->timeScale<<','<<turnLayer.weight<<','<<gait<<','<<stage.frames<<','<<headingDelta<<','<<headingDeltaValid<<','<<potion<<'\n';
    u2Trace.first=false;u2Trace.turnCalls=0;u2Trace.forwardCalls=0;u2Trace.turnMode=-1;u2Trace.turnRequest=0.;u2Trace.turnApplied=0.;u2Trace.turnYaw=0.;
    ++u2Trace.rows;if((u2Trace.rows%32)==0)u2Trace.out.flush();
    if(!u2Trace.out){u2Trace.failed=true;U2StopTrace();Log("U2 trace write failed; gameplay unchanged");}
}


// 0.4.31 water boundary diagnostic. No ray casts, state manipulation, animation
// overrides, physics calls, or writes to cached collision fields. Observe only
// the hero's existing collision spatial sample and native blended pose.
struct WaterTraceState {
    std::ofstream out;
    ULONGLONG epoch=0,wetUntil=0;
    std::uint32_t lastGame=0;
    unsigned episode=0,rows=0;
    bool seen=false,failed=false;
} waterTrace;
void WaterTraceReset() {
    waterTrace.wetUntil=0;waterTrace.seen=false;
    if(waterTrace.out.is_open())waterTrace.out.flush();
}
bool WaterTraceOpen() {
    if(waterTrace.failed||waterTrace.rows>=16000)return false;
    if(waterTrace.out.is_open())return true;
    wchar_t exe[32768]{};const DWORD n=GetModuleFileNameW(nullptr,exe,static_cast<DWORD>(sizeof(exe)/sizeof(exe[0])));
    if(n>0&&n<sizeof(exe)/sizeof(exe[0]))waterTrace.out.open(std::filesystem::path(exe).parent_path()/L"G2NRSprint-water.csv",std::ios::trunc);
    if(!waterTrace.out){waterTrace.out.clear();waterTrace.out.open("G2NRSprint-water.csv",std::ios::trunc);}
    if(!waterTrace.out){waterTrace.failed=true;Log("water trace unavailable; gameplay unchanged");return false;}
    waterTrace.epoch=GetTickCount64();
    auto& out=waterTrace.out;out.imbue(std::locale::classic());out<<std::fixed<<std::setprecision(4);
    out<<"time_s,episode,game_ms,y,w,back,strafe,weapon,hands_busy,body,action,state,water_level,old_water_level,above_floor,feet_y,head_y,knee_depth,chest_depth,spatial_valid,floor_poly,water_poly,floor_vob,stair,floor_y,water_y,depth,steep_up,steep_down,block,actor_x,actor_y,actor_z,at_x,at_y,at_z,root_trans_x,root_trans_y,root_trans_z,time_scale,wade_overlay";
    for(const char* name:{"root","pelvis","lhand","rhand","lfoot","rfoot"})
        out<<','<<name<<"_x,"<<name<<"_y,"<<name<<"_z";
    for(int i=0;i<6;++i)out<<",ani"<<i<<",type"<<i<<",phase"<<i<<",frames"<<i<<",fps"<<i<<",fade"<<i<<",weight"<<i;
    out<<'\n';out.flush();
    Log("water trace started: native depth, pelvis blend, contact coordinates; gameplay unchanged");
    return true;
}
void WaterTraceFrame(zCModel* model) {
    if(changingWorld||shuttingDown||state.saving||!player||!model||model!=player->GetModel()
       ||!player->GetHomeWorld()||!ztimer||!Context())return;
    const auto* ai=player->GetAnictrl();
    if(!ai||ai->model!=model||ai->vob!=player)return;
    const auto now=GetTickCount64();
    const int action=ai->GetActionMode();
    const bool wet=ai->waterLevel!=0||action==ANI_ACTION_WATERWALK||action==ANI_ACTION_SWIM||action==ANI_ACTION_DIVE;
    if(wet) {
        if(!waterTrace.wetUntil||now>=waterTrace.wetUntil){++waterTrace.episode;waterTrace.seen=false;}
        waterTrace.wetUntil=now+2000;
    }
    if(!waterTrace.wetUntil||now>=waterTrace.wetUntil){if(waterTrace.wetUntil)WaterTraceReset();return;}
    const auto time=static_cast<std::uint32_t>(ztimer->totalTime);
    if(waterTrace.seen&&time-waterTrace.lastGame<20)return;
    if(!TurnRig(model)||!WaterTraceOpen())return;
    waterTrace.seen=true;waterTrace.lastGame=time;
    const auto pos=player->GetPositionWorld(),at=player->GetAtVectorWorld();
    const auto* object=player->GetCollisionObject();
    const zCCollObjectCharacter* cc=nullptr;
    if(object) {
        const auto* cls=object->GetCollObjClass();
        if(cls==zCCollObjectCharacter::S_GetCollObjClass()||cls==&oCCollObjectCharacter::s_oCollObjClass)
            cc=static_cast<const zCCollObjectCharacter*>(object);
    }
    const auto* spatial=cc?&cc->m_oSpatialState:nullptr;
    const bool sv=spatial&&!spatial->m_bIsUninited;
    const bool floor=sv&&spatial->m_poFloorPoly,water=sv&&spatial->m_poWaterPoly;
    const float fy=sv&&std::isfinite(spatial->m_fFloorY)?spatial->m_fFloorY:-999999.f;
    const float wy=sv&&std::isfinite(spatial->m_fWaterY)?spatial->m_fWaterY:-999999.f;
    const bool depth=floor&&water&&fy>-999999.f&&wy>-999999.f&&wy>=fy;
    const bool back=zinput&&zinput->GetState(zLOGICKEY_DOWN)>.5f;
    const bool strafe=zinput&&(zinput->GetState(zLOGICKEY_STRAFELEFT)>.5f||zinput->GetState(zLOGICKEY_STRAFERIGHT)>.5f);
    auto& out=waterTrace.out;
    out<<double(now-waterTrace.epoch)*.001<<','<<waterTrace.episode<<','<<time<<','<<state.enabled<<','<<ForwardHeld()<<','<<back<<','<<strafe<<','<<player->GetWeaponMode()<<','<<bool(player->GetLeftHand()||player->GetRightHand())<<','<<(player->GetBodyState()&BS_ONLY_STATE)<<','<<ai->GetActionMode()<<','<<int(ai->state)<<','<<ai->waterLevel<<','<<int(ai->oldWaterLevel)<<','<<ai->aboveFloor<<','<<ai->feetY<<','<<ai->headY<<','<<ai->config.zMV_WATER_DEPTH_KNEE<<','<<ai->config.zMV_WATER_DEPTH_CHEST<<','<<sv<<','<<floor<<','<<water<<','<<(sv&&spatial->m_bFloorIsVob)<<','<<(sv&&spatial->m_bFloorIsStair)<<','<<fy<<','<<wy<<','<<(depth?wy-fy:-1.f)<<','<<(cc&&cc->m_oInterferenceReport.blocking.floorTooSteepUp)<<','<<(cc&&cc->m_oInterferenceReport.blocking.floorTooSteepDown)<<','<<int(ai->forceModelHalt)<<','<<pos[0]<<','<<pos[1]<<','<<pos[2]<<','<<at[0]<<','<<at[1]<<','<<at[2]<<','<<model->vobTrans[0]<<','<<model->vobTrans[1]<<','<<model->vobTrans[2]<<','<<model->timeScale<<','<<WadeModel(model);
    for(int j:{0,1,11,18,28,32}) {
        auto mat=player->GetTrafoModelNodeToWorld(model->nodeList[j]);
        out<<','<<mat[0][3]<<','<<mat[1][3]<<','<<mat[2][3];
    }
    // A validated fixed-size pelvis channel list includes outgoing source
    // and incoming target simultaneously, even when a BLEND has no MAN.
    const auto* node=model->nodeList[1];
    const int count=node->numNodeAnis;
    for(int j=0;j<6;++j) {
        const zCModelAniActive* active=nullptr;float weight=-1.f;
        if(count>=0&&count<=6&&j<count) {
            const auto& entry=node->nodeAniList[j];bool valid=false;
            for(int k=0;k<6;++k)if(entry.modelAni&&entry.modelAni==model->aniChannels[k])valid=true;
            if(valid){active=entry.modelAni;weight=entry.weight;}
        }
        if(active&&active->protoAni){
            const auto* p=active->protoAni;
            out<<','<<p->aniName.ToChar()<<','<<int(p->aniType)<<','<<active->actFrame<<','<<p->numFrames<<','<<p->fpsRate<<','<<active->isFadingOut<<','<<weight;
        }else out<<",,-1,-1,0,0,0,-1";
    }
    out<<'\n';++waterTrace.rows;
    if(waterTrace.rows%20==0||waterTrace.rows>=16000)out.flush();
    if(!out){waterTrace.failed=true;WaterTraceReset();Log("water trace write failed; gameplay unchanged");}
}

void ApplyTurnNode(zCModelNodeInst* node,zCModel* model) {
    if (!turnLayer.scoped||model!=turnLayer.model||!node||!turnLayer.ani||
        turnLayer.weight<=0.||(turnLayer.channels.leg==0.&&turnLayer.channels.body==0.&&turnLayer.channels.look==0.)) return;
    int index=-1;
    for (int j=1;j<34;++j) if (model->nodeList[j]==node) {index=j;break;}
    if (index<1||turnLayer.changed[index].valid) return;
    // The magic run shares the complete R3 leg, pelvis and spine samples.
    // Its right arm and hand are deliberately different: keep the rune pose.
    if (turnLayer.magic&&index>=15&&index<=19) return;
    int tableIndex=-1;
    for (int j=0;j<18;++j) if (turnt2::data::joint[j]==index) {tableIndex=j;break;}
    if (tableIndex<0||node->numNodeAnis<1||node->numNodeAnis>6) return;
    zCModelAniActive* active=nullptr;float animWeight=0.f;
    for (int j=0;j<node->numNodeAnis;++j) {
        const auto& it=node->nodeAniList[j];
        if (it.modelAni&&it.modelAni->protoAni==turnLayer.ani) {
            active=it.modelAni;animWeight=it.weight;break;
        }
    }
    if (!active||!std::isfinite(active->actFrame)||!std::isfinite(animWeight)||animWeight<=0.f) return;
    const double phase=active->actFrame;
    const double w=turnt2::clamp(turnLayer.weight,0.,1.)*turnt2::clamp(animWeight,0.,1.);
    const auto& in=turnLayer.channels;
    turnt2::Sample sampler[3]={{in.leg,phase,gaitR3},{in.body,phase,gaitR3},{in.look,phase,gaitR3}};
    auto axis=sampler[turnt2::data::channel[tableIndex]].get(tableIndex+2);
    if (index==6) axis=axis+sampler[2].get(1)-sampler[1].get(1);
    float m[4][4]{};
    auto& c=turnLayer.changed[index];
    for (int k=0;k<3;++k) for (int j=0;j<4;++j) {
        const float value=node->trafo[k][j];
        if (!std::isfinite(value)) return;
        c.raw[k][j]=value;m[k][j]=value;
    }
    m[3][3]=1.f;
    if (index==1) {
        auto p=sampler[0].get(0);
        p.y+=.00175*std::abs(turnt2::clamp(in.look,-145.,145.)-turnt2::clamp(in.body,-145.,145.));
        m[0][3]+=float(w*p.x);m[1][3]+=float(w*p.y);m[2][3]+=float(w*p.z);
    }
    turnt2::rotate(m,axis*w);
    for (int k=0;k<3;++k) for (int j=0;j<4;++j)
        if (!std::isfinite(m[k][j])) return;
    for (int k=0;k<3;++k) for (int j=0;j<4;++j) {
        c.adjusted[k][j]=m[k][j];node->trafo[k][j]=m[k][j];
    }
    c.valid=true;c.identity=node;
    if (!turnLayer.logged) {
        turnLayer.logged=true;char msg[160]{};
        std::snprintf(msg,sizeof(msg),"T2/R3 turn layer active: rate=%.1f weight=%.2f magic=%d",in.leg,w,turnLayer.magic);Log(msg);
    }
}
// Phase-aware, player-only local pose layer for the native S_FALLDN and R1 V6.
// Deliberately leaves root movement, engine state, damage, collision and
// native animation graph untouched. The other approved authored variants
// have new root tracks/durations and require separate native-landing tracing.
struct FallPoseState {
    using Changed=TurnState::Changed;
    std::array<Changed,34> changed{};
    G2NRSprint::fallpose::AirClock clock;
    G2NRSprint::fallpose::Observation observation;
    G2NRSprint::fallpose::FloorSignal floorSignal;
    zCModel* model=nullptr;
    oCNpc* hero=nullptr;
    zCWorld* world=nullptr;
    zCModelAni* hold=nullptr;
    zCModelAni* selected=nullptr;
    std::uint32_t ms=0,selectedMs=0,lastHoldMs=0,serial=0;
    bool seen=false,holdSeen=false,airScope=false,landScope=false;
    bool magic=false,choiceMade=false,faith2=false,landingSeen=false;
    bool airLogged=false,landingLogged=false,landingEventLogged=false;
    unsigned airNodes=0,landNodes=0,airNonzero=0,airRetained=0,airOverwritten=0,airReapplied=0;
    unsigned nativeStandCalls=0;bool groundedRecovery=false,magicExitObserved=false;
    zCModelAni* magicExitClip=nullptr;
    double airMaxAngle=0.;
    std::array<bool,34> airChanged{};
};
FallPoseState fallPose;
std::uint32_t fallSerial=0;
void UndoFall(zCModel* model) {
    const bool same=model&&player&&fallPose.model==model&&fallPose.hero==player
        &&fallPose.world==player->GetHomeWorld()&&model->nodeList.GetNumInList()==34;
    for(int i=1;i<34;++i) {
        auto& c=fallPose.changed[i];if(!c.valid)continue;
        if(same&&model->nodeList[i]==c.identity) {
            auto* n=model->nodeList[i];bool unchanged=true;
            for(int k=0;k<3;++k)for(int j=0;j<4;++j)
                unchanged=unchanged&&n->trafo[k][j]==c.adjusted[k][j];
            if(unchanged)for(int k=0;k<3;++k)for(int j=0;j<4;++j)n->trafo[k][j]=c.raw[k][j];
        }
        c.valid=false;
    }
}
void ClearFall() {
    UndoFall(player&&player->GetHomeWorld()?player->GetModel():nullptr);
    fallPose=FallPoseState{};
}
bool FallPoseIdentity(zCModel* model) {
    return model&&player&&fallPose.model==model&&fallPose.hero==player&&
           fallPose.world==player->GetHomeWorld();
}
void BindFall(zCModel* model) {
    if(FallPoseIdentity(model))return;
    ClearFall();fallPose.model=model;fallPose.hero=player;
    fallPose.world=player?player->GetHomeWorld():nullptr;
}
bool FallPoseAllowed(zCModel* model) {
    if(!model||!player||model!=player->GetModel()||!player->GetHomeWorld()||
       !MotionEnabled()||gaitR3||!Context()||state.saving||changingWorld||shuttingDown||!ztimer||
       !Compatible(model)||!ModelHasOwn(model)||!TurnRig(model)||
       !HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND")))return false;
    auto* ai=player->GetAnictrl();
    const int mode=player->GetWeaponMode(),bs=player->GetBodyState();
    return ai&&ai->model==model&&ai->vob==player&&ai->waterLevel==0&&!(bs&BS_MOD_ACTIVE)&&
        (mode==NPC_WEAPON_NONE||mode==NPC_WEAPON_MAG)&&
        (mode==NPC_WEAPON_MAG||(!player->GetLeftHand()&&!player->GetRightHand()))&&
        !player->GetInteractMob()&&!player->interactItem&&!ClimbBusy(model)&&
        !WadeBusy(model)&&!WadeNativeBusy(model);
}
void LogAirEnd() {
    if(!fallPose.holdSeen)return;
    char msg[340]{};
    std::snprintf(msg,sizeof(msg),"Air3 end #%u: applied_nodes=%u nonzero=%u retained=%u overwritten=%u reblends=%u max_deg=%.1f duration=%.3fs drop=%.1fcm down=%.1fcm/s horizontal=%.1fcm/s",
        fallPose.serial,fallPose.airNodes,fallPose.airNonzero,fallPose.airRetained,fallPose.airOverwritten,fallPose.airReapplied,fallPose.airMaxAngle,fallPose.clock.elapsed,
        fallPose.observation.drop(),-fallPose.observation.up,fallPose.observation.horizontal);
    Log(msg);
}
void BeginFallPose(zCModel* model) {
    if(!player||model!=player->GetModel())return;
    UndoFall(model);fallPose.airScope=false;fallPose.landScope=false;fallPose.airChanged.fill(false);
    BindFall(model);
    if(!FallPoseAllowed(model)) {LogAirEnd();ClearFall();return;}
    const bool mag=player->GetWeaponMode()==NPC_WEAPON_MAG;
    const auto now=static_cast<std::uint32_t>(ztimer->totalTime);
    auto* ai=player->GetAnictrl();
    auto* base=model->modelProtoList[0];
    auto* hold=const_cast<zCModelAni*>(ProtoAni(base,"S_FALLDN"));
    const bool graph=NativeFrames(base,"S_FALLDN",1)&&hold&&hold->aniID>=0&&
                     model->GetAniFromAniID(hold->aniID)==hold;
    auto* active=graph?model->GetActiveAni(hold):nullptr;
    const bool holding=active&&active->protoAni==hold;
    if(holding) {
        if(!fallPose.holdSeen) {
            if(DetectLandingVariant(model)!=LandVariant::Normal)return;
            fallPose.serial=++fallSerial;fallPose.clock.start();fallPose.observation.reset();fallPose.floorSignal.reset();
            fallPose.hold=hold;fallPose.ms=now;fallPose.seen=true;
            fallPose.holdSeen=true;fallPose.airNodes=0;fallPose.airLogged=false;
            fallPose.airNonzero=fallPose.airRetained=fallPose.airOverwritten=fallPose.airReapplied=0;fallPose.airMaxAngle=0.;
            fallPose.landingEventLogged=false;fallPose.nativeStandCalls=0;fallPose.groundedRecovery=false;fallPose.magicExitObserved=false;fallPose.magicExitClip=nullptr;
            fallPose.choiceMade=false;fallPose.faith2=false;fallPose.selected=nullptr;
            fallPose.landingSeen=false;fallPose.landingLogged=false;fallPose.landNodes=0;
            Log("Air3 native S_FALLDN episode started (visual only)");
        }
        const auto pos=player->GetPositionWorld();
        const double dt=double(now-fallPose.ms)*.001;
        if(now!=fallPose.ms) {
            const double dy=fallPose.observation.valid?double(pos[1])-fallPose.observation.y:0.;
            fallPose.floorSignal.sample(ai->aboveFloor,dy);
            fallPose.ms=now;
        }
        fallPose.observation.sample(now,pos[0],pos[1],pos[2]);
        if(!fallPose.clock.active)fallPose.clock.start();
        fallPose.clock.advance(dt,fallPose.floorSignal.valid?ai->aboveFloor:2000.,-fallPose.observation.up,active->isFadingOut);
        fallPose.magic=mag;fallPose.lastHoldMs=now;
        fallPose.airScope=fallPose.clock.active&&fallPose.clock.weight>0.&&!(mag&&fallPose.landingEventLogged);
    } else {
        if(fallPose.holdSeen)LogAirEnd();
        fallPose.holdSeen=false;fallPose.hold=nullptr;fallPose.clock.reset();
    }
    if(fallPose.selected) {
        auto* p=model->GetActiveAni(fallPose.selected);
        if(p&&p->protoAni==fallPose.selected&&fallPose.selected->numFrames==49&&
           std::fabs(fallPose.selected->fpsRate-50.f)<.01f) {
            fallPose.landingSeen=true;fallPose.landScope=fallPose.faith2;
        } else if(fallPose.landingSeen||now-fallPose.selectedMs>500u) {
            if(fallPose.landingSeen&&fallPose.faith2) {
                char msg[128]{};
                std::snprintf(msg,sizeof(msg),"Faith2 visual landing end: applied_nodes=%u",fallPose.landNodes);Log(msg);
            }
            fallPose.selected=nullptr;fallPose.choiceMade=false;fallPose.faith2=false;
            fallPose.landingSeen=false;fallPose.landingLogged=false;fallPose.landNodes=0;
        }
    }
}
void EndFallPose(zCModel* model) {
    if(FallPoseIdentity(model)&&model->nodeList.GetNumInList()==34){
        for(int i=1;i<34;++i)if(fallPose.airChanged[i]&&fallPose.changed[i].valid&&model->nodeList[i]==fallPose.changed[i].identity){
            const auto& c=fallPose.changed[i];auto* node=model->nodeList[i];bool equal=true;
            for(int k=0;k<3;++k)for(int j=0;j<4;++j)equal=equal&&node->trafo[k][j]==c.adjusted[k][j];
            if(equal)++fallPose.airRetained; else ++fallPose.airOverwritten;
        }
        fallPose.airScope=false;fallPose.landScope=false;
    }
}
void ApplyFallNode(zCModelNodeInst* node,zCModel* model) {
    if(!node||!model||(!fallPose.airScope&&!fallPose.landScope)||!FallPoseIdentity(model))return;
    int index=-1;for(int j=1;j<34;++j)if(model->nodeList[j]==node){index=j;break;}
    if(index<1||fallPose.changed[index].valid)return;
    const int tableIndex=G2NRSprint::fallpose::jointIndex(index);
    if(tableIndex<0||node->numNodeAnis<1||node->numNodeAnis>6)return;
    using namespace G2NRSprint::fallpose;
    Vec airDelta{},landDelta{},pelvisDelta{};
    bool applyAir=false,applyLand=false;
    for(int j=0;j<node->numNodeAnis;++j){
        const auto& it=node->nodeAniList[j];auto* a=it.modelAni;
        if(!a||!a->protoAni||!std::isfinite(it.weight)||it.weight<=0.f)continue;
        const double w=clamp(it.weight,0.,1.);
        if(fallPose.airScope&&a->protoAni==fallPose.hold){
            airDelta=scale(air(fallPose.magic,fallPose.clock.phase,tableIndex),w*fallPose.clock.weight);
            applyAir=true;
        }
        if(fallPose.landScope&&a->protoAni==fallPose.selected&&std::isfinite(a->actFrame)){
            landDelta=scale(landing(fallPose.magic,a->actFrame,tableIndex),w);
            if(index==1)pelvisDelta=scale(landing(fallPose.magic,a->actFrame,-1),w);
            applyLand=true;
        }
    }
    if(!applyAir&&!applyLand)return;
    float m[4][4]{};auto& c=fallPose.changed[index];
    for(int k=0;k<3;++k)for(int j=0;j<4;++j){
        const float v=node->trafo[k][j];if(!std::isfinite(v))return;
        m[k][j]=v;c.raw[k][j]=v;
    }
    m[3][3]=1.f;
    if(applyAir)turnt2::rotate(m,{airDelta.x,airDelta.y,airDelta.z});
    if(applyLand){
        turnt2::rotate(m,{landDelta.x,landDelta.y,landDelta.z});
        if(index==1){m[0][3]+=float(pelvisDelta.x);m[1][3]+=float(pelvisDelta.y);m[2][3]+=float(pelvisDelta.z);}
    }
    for(int k=0;k<3;++k)for(int j=0;j<4;++j)if(!std::isfinite(m[k][j]))return;
    for(int k=0;k<3;++k)for(int j=0;j<4;++j){c.adjusted[k][j]=m[k][j];node->trafo[k][j]=m[k][j];}
    c.valid=true;c.identity=node;
    if(applyAir){
        ++fallPose.airNodes;
        const double degrees=std::sqrt(airDelta.x*airDelta.x+airDelta.y*airDelta.y+airDelta.z*airDelta.z)*57.29577951308232;
        if(degrees>.05){++fallPose.airNonzero;fallPose.airChanged[index]=true;fallPose.airMaxAngle=std::fmax(fallPose.airMaxAngle,degrees);}
        if(!fallPose.airLogged){fallPose.airLogged=true;Log("Air3 visual channel applied");}
    }
    if(applyLand){
        ++fallPose.landNodes;
        if(!fallPose.landingLogged){fallPose.landingLogged=true;Log("Faith2 visual landing channel applied");}
    }
}
// Called only when the native impact actually occurs. The original engine
// short-fall redirect has already made its own compatibility checks.
// Do not choose a different animation ID or change its native root/damage.
zCModelAni* MagicExitTarget(zCModel*,bool);
zCModelAni* RecordFallLanding(zCAIPlayer* ai,zCModelAni* native,zCModelAni* selected){
    if(!ai||!native||!selected||!player||ai!=player->GetAnictrl()||
       ai->vob!=player||!ztimer||!MotionEnabled())return selected;
    auto* model=player->GetModel();
    if(!model||!FallPoseIdentity(model))return selected;
    const auto now=static_cast<std::uint32_t>(ztimer->totalTime);
    const bool recent=fallPose.holdSeen||(fallPose.serial&&now-fallPose.lastHoldMs<=250u);
    if(!recent||!Eq(native->aniName,"T_FALLDN_2_STAND"))return selected;
    if(fallPose.landingEventLogged){
        // A reentrant native ground callback may repeat the same impact
        // while the chosen slot is armed, even before an active channel exists.
        for(auto& v:nativeFallVariants)if(v.magic==(player->GetWeaponMode()==NPC_WEAPON_MAG)&&VariantPresent(model,v)&&v.slot.armed&&
            (v.pending||v.inStart||NativeVariantActive(model,v)))return v.slot.ani;
        return selected;
    }
    fallPose.landingEventLogged=true;
    const bool eligible=selected!=native&&!gaitR3&&Eq(selected->aniName,"T_FALLDN_2_RUNL")&&
        selected->numFrames==49&&std::fabs(selected->fpsRate-50.f)<.01f&&FallPoseAllowed(model);
    const char* variant=eligible?"V6":"native";
    const bool valid=fallPose.observation.valid&&now-fallPose.observation.ms<=250u;
    const double drop=fallPose.observation.drop(),down=-fallPose.observation.up,forward=fallPose.observation.horizontal;
    const bool w=ForwardHeld(),mag=player->GetWeaponMode()==NPC_WEAPON_MAG;
    if(mag&&!gaitR3&&w&&selected==native&&FallPoseAllowed(model)&&OwnOverlay(*player)&&
       ProtoAni(model->modelProtoList[0],"T_FALLDN_2_STAND")==native&&
       NativeFrames(model->modelProtoList[0],"T_FALLDN_2_STAND",11)&&
       DetectLandingVariant(model)==LandVariant::Normal&&!ConflictingRunOverlay(model)&&
       MagicExitTarget(model,true)&&MagicExitTarget(model,false)){
        const int id=model->GetAniIDFromAniName(zSTRING("T_FALLDN_2_RUNL"));
        auto* prior=id>=0?model->GetAniFromAniID(id):nullptr;
        bool owned=false;
        for(int i=1;i<model->modelProtoList.GetNumInList();++i)
            if(NamedPrototype(model->modelProtoList[i],"G2NR_SPRINT_FALL")&&
               prior&&ProtoAni(model->modelProtoList[i],"T_FALLDN_2_RUNL")==prior)owned=true;
        if(owned&&prior->numFrames==49&&std::fabs(prior->fpsRate-50.f)<.01f&&Eq(prior->nextAniName,"S_RUNL")){
            const bool faith=G2NRSprint::fallpose::chooseFaith2(now^(fallPose.serial*0x85ebca6bu)^
                static_cast<std::uint32_t>(GetTickCount64()),down,valid);
            auto* p=faith?ArmNativeFall(model,prior,true,NativeFallKind::Faith):prior;
            if(p!=prior){selected=p;variant="Faith2-native";}
            else{p=ArmNativeFall(model,prior,true,NativeFallKind::MagicV6);if(p!=prior){selected=p;variant="Magic-V6-native";}}
            if(selected!=native)Log("moving fall landing (magic; preloaded slot)");
        }
    }
    // Only confirmed non-damaging native T_FALLDN_2_STAND impacts, strongly
    // vertical and slow horizontally. The authored Hard clips start from rest;
    // replacing a 4m/s running landing would incorrectly discard momentum.
    const bool hardKinematic=G2NRSprint::fallpose::hardCandidate(drop,down,forward,ai->aboveFloor);
    const bool hard=valid&&!mag&&!gaitR3&&FallPoseAllowed(model)&&
        ProtoAni(model->modelProtoList[0],"T_FALLDN_2_STAND")==native&&
        DetectLandingVariant(model)==LandVariant::Normal&&!ConflictingRunOverlay(model)&&
        hardKinematic;
    const bool hardSpace=hard&&w&&eligible&&ai->CheckEnoughSpaceMoveForward(1);
    if(hardSpace){
        auto* replacement=ArmNativeFall(model,selected,false,NativeFallKind::HardRun);
        if(replacement!=selected){variant="Hard-Low-Start";selected=replacement;}
    }else if(hard&&!w&&selected==native){
        auto* replacement=ArmNativeFall(model,selected,false,NativeFallKind::HardStand);
        if(replacement!=selected){variant="Hard-Stand";selected=replacement;}
    }
    if(drop>=180.&&forward<=120.){
        bool runReady=false,standReady=false;
        for(auto& v:nativeFallVariants)if(!v.slot.failed&&VariantPresent(model,v)&&v.slot.ani){
            if(v.kind==NativeFallKind::HardRun)runReady=true;
            if(v.kind==NativeFallKind::HardStand)standReady=true;
        }
        char gate[220]{};std::snprintf(gate,sizeof(gate),"hard gate #%u: kinematic=%d valid=%d graph=%d W=%d runReady=%d standReady=%d space=%d chosen=%s",
            fallPose.serial,hardKinematic,valid,hard,w,runReady,standReady,hardSpace,variant);Log(gate);
    }
    if(eligible&&std::strcmp(variant,"V6")==0){
        const bool chosen=G2NRSprint::fallpose::chooseFaith2(now^(fallPose.serial*0x85ebca6bu)^
              static_cast<std::uint32_t>(GetTickCount64()),down,valid);
        if(chosen){auto* replacement=ArmNativeFall(model,selected,mag,NativeFallKind::Faith);if(replacement!=selected){variant="Faith2-native";selected=replacement;}}
    }
    char msg[300]{};
    std::snprintf(msg,sizeof(msg),"fall impact #%u: native=%s resolved=%s variant=%s W=%d body=%d drop_cm=%.1f down_cm_s=%.1f horiz_cm_s=%.1f floor_cm=%.1f",
       fallPose.serial,native->aniName.ToChar(),selected->aniName.ToChar(),
       variant,ForwardHeld()?1:0,
       player->GetBodyState()&BS_ONLY_STATE,fallPose.observation.drop(),-fallPose.observation.up,
       fallPose.observation.horizontal,static_cast<double>(ai->aboveFloor));
    Log(msg);return selected;
}

void __fastcall BlendPelvis(zCModelNodeInst*,void*,zCModel*);
auto PelvisBlendHook=Union::CreateHook(SIGNATURE_OF(&zCModelNodeInst::CalcBlending),
    &BlendPelvis,Union::HookType::Hook_Detours);
void __fastcall BlendPelvis(zCModelNodeInst* node,void* edx,zCModel* model) {
    // Native has another blend call site outside AdvanceAnis. If it
    // refreshes a sampled Air3 joint while the same hold is still valid,
    // use precisely the last validated phase without advancing the clock.
    bool replay=false;int index=-1;
    if(node&&model&&!fallPose.airScope&&fallPose.holdSeen&&fallPose.hold&&!(fallPose.magic&&fallPose.landingEventLogged)&&
       FallPoseIdentity(model)&&ztimer&&fallPose.clock.weight>0.&&
       static_cast<std::uint32_t>(ztimer->totalTime)-fallPose.ms<=50u&&
       FallPoseAllowed(model)&&model->IsAniActive(fallPose.hold)) {
        for(int i=1;i<34;++i)if(model->nodeList[i]==node){index=i;break;}
        if(index>0&&G2NRSprint::fallpose::jointIndex(index)>=0){
            auto& c=fallPose.changed[index];
            if(c.valid&&c.identity==node){
                bool equal=true;for(int k=0;k<3;++k)for(int j=0;j<4;++j)equal=equal&&node->trafo[k][j]==c.adjusted[k][j];
                if(equal)for(int k=0;k<3;++k)for(int j=0;j<4;++j)node->trafo[k][j]=c.raw[k][j];
                c.valid=false;
            }
            replay=true;
        }
    }
    PelvisBlendHook(node,edx,model);
    ApplyTurnNode(node,model);
    if(replay){fallPose.airScope=true;ApplyFallNode(node,model);fallPose.airScope=false;
        if(index>0&&fallPose.changed[index].valid)++fallPose.airReapplied;
    }else ApplyFallNode(node,model);
    if (!node||!model||!MotionEnabled()||state.saving||changingWorld||shuttingDown||
        !player||model!=player->GetModel()||model->nodeList.GetNumInList()!=34||
        model->nodeList[1]!=node||!Compatible(model)||!ModelHasOwn(model)||
        !HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND"))) return;
    auto* ai=player->GetAnictrl();
    if (!ai||ai->waterLevel!=0||(player->GetBodyState()&BS_MOD_ACTIVE)) return;
    const int count=node->numNodeAnis;
    if (count<1||count>6) return;
    const ULONGLONG now=GetTickCount64();
    const auto native=node->trafo.GetTranslation();
    const bool previousValid=flatPreviousModel==model&&now-flatPreviousAt<150;
    const auto previous=previousValid?flatPreviousPos:native;
    // Keep a previous displayed local position even in the final single
    // take-off channel, so the very first blend starts at the real pose.
    flatPreviousModel=model; flatPreviousPos=native; flatPreviousAt=now;
    bool takeoff=false,hold=false,landing=false,lateTakeoff=false;
    for (int i=0;i<count;++i) {
        const auto* active=node->nodeAniList[i].modelAni;
        if (!active||!active->protoAni) return;
        const auto* ani=active->protoAni;
        const auto& n=ani->aniName;
        if (TakeoffName(n)&&ani->numFrames==21&&std::fabs(ani->fpsRate-25.f)<0.01f) {
            takeoff=true; lateTakeoff=lateTakeoff||active->actFrame>=18.f;
        } else if (Eq(n,"S_JUMP")&&ani->numFrames==1) hold=true;
        else if (OrdinaryLandingName(n)&&ani->numFrames==LandingFrames()&&std::fabs(ani->fpsRate-50.f)<0.01f) landing=true;
        else {flatBlendModel=nullptr; flatBlendUntil=0; return;}
    }
    // Both feet approach the floor during the last few frames only on a
    // flat running jump. In the slope captures the hold begins high above ground.
    if (takeoff&&(lateTakeoff||hold||landing)&&ai->aboveFloor>=-15.f&&ai->aboveFloor<=12.f) {
        flatBlendModel=model; flatBlendUntil=now+1200;
    }
    if (flatBlendModel!=model||now>flatBlendUntil||!(lateTakeoff||hold||landing)) return;
    zVEC3 total(0.f);
    float sum=0.f;
    for (int i=0;i<count;++i) {
        const auto& entry=node->nodeAniList[i];
        if (!std::isfinite(entry.weight)||entry.weight<0.f||entry.weight>1.01f) return;
        zVEC3 v;
        // Interpolate position samples even when ZenGin selects a discrete
        // master translation. The timer, frame counts and rotations are unchanged.
        if (!PelvisSample(entry.modelAni,v,true)) return;
        // The 0.4.10 trace shows the sole still ~20 cm above the floor
        // at the final take-off pose, then the visible pelvis descends
        // ~20 cm only after the floor contact. Distribute part of that
        // descent across the last 2.5 authored frames of the same flat
        // take-off. Keep the root/actor/collision trajectory native.
        // Fade this offset out with the actual take-off channel weight;
        // never apply it to S_JUMP, J1 or the medium-fall graph.
        const auto* active=entry.modelAni;
        if (TakeoffName(active->protoAni->aniName) && lateTakeoff) {
            const float p=std::fmin(1.f,std::fmax(0.f,(active->actFrame-18.5f)/2.5f));
            const float ease=p*p*(3.f-2.f*p);
            v[1]-=10.f*ease;
        }
        for (int k=0;k<3;++k) total[k]+=v[k]*entry.weight;
        sum+=entry.weight;
    }
    if (!std::isfinite(sum)||sum<0.001f) return;
    zVEC3 blended;
    float correction2=0.f, step2=0.f;
    for (int k=0;k<3;++k) {
        blended[k]=total[k]/sum;
        const float d=blended[k]-native[k], step=blended[k]-previous[k];
        correction2+=d*d; step2+=step*step;
    }
    // The old per-frame nearest-sample check rejected legitimate master
    // changes mid-fade (visible as missing pb samples in the trace).
    // Only operate on the verified 21/1/41-frame graph above, bound the
    // maximum correction, and rate-limit against the preceding rendered pose.
    if (!std::isfinite(correction2)||!std::isfinite(step2)||correction2>35.f*35.f) return;
    const float dt=ztimer&&std::isfinite(ztimer->frameTimeFloatSecs)?
        std::fmin(0.05f,std::fmax(0.002f,ztimer->frameTimeFloatSecs)):0.01f;
    const float maxStep=std::fmin(6.f,240.f*dt);
    if (previousValid&&step2>maxStep*maxStep) {
        const float f=maxStep/std::sqrt(step2);
        for (int k=0;k<3;++k) blended[k]=previous[k]+(blended[k]-previous[k])*f;
    }
    node->trafo.SetTranslation(blended);
    flatPreviousPos=blended;
}

bool RecoverDisabledBrake(zCModel* model) {
    // A real brake is a half-second transition. If the user has turned
    // sprint OFF and released forward, a continuously active brake can
    // no longer veto removal forever. Use normal native overlay removal,
    // with the 0.4.1 lifetime pins still in place, only on safe ground.
    auto* ai=player?player->GetAnictrl():nullptr;
    const int bs=player?player->GetBodyState():0;
    const int body=bs & BS_ONLY_STATE;
    const bool safe=model && ai && zinput && Compatible(model) && (!state.enabled || (gaitR3&&!PotionActive(model)))
        && BrakingActive(model) && !ForwardHeld() && !(bs&BS_MOD_ACTIVE) && !player->GetInteractMob()
        && !player->interactItem && ai->waterLevel==0
        && ai->aboveFloor>=-20.f && ai->aboveFloor<=20.f
        && ai->GetActionMode()<=ANI_ACTION_RUN
        && (body==BS_STAND || body==BS_RUN || body==BS_SPRINT)
        && !LandingActive(model) && !WadeBusy(model) && !WadeNativeBusy(model);
    if (!safe) {disabledBrakeModel=nullptr;disabledBrakeSince=0;return false;}
    const ULONGLONG now=GetTickCount64();
    if (disabledBrakeModel!=model || !disabledBrakeSince) {
        disabledBrakeModel=model;disabledBrakeSince=now;return false;
    }
    if (now-disabledBrakeSince<1400) return false;
    disabledBrakeModel=nullptr;disabledBrakeSince=0;
    Log("disabled brake recovery: forward released and grounded");
    Remove();RemoveWade();
    return true;
}
void Tick() {
    if (shuttingDown || changingWorld || !ogame || !player || !player->GetHomeWorld()) return;
    if (knownHero!=player || knownWorld!=player->GetHomeWorld()) {
        disabledBrakeSince=0;disabledBrakeModel=nullptr;
        state.reset(); knownHero=player; knownWorld=player->GetHomeWorld(); loggedUnsupported=false; landOverlayFailed=false; fallOverlayFailed=false; wadeOverlayFailed=false;
        previousLanding=false; previousLandingBody=-1; previousBraking=false;
    r3TraceBrakeStart=0;r3TraceBrakeModel=nullptr;
        RemoveWade(); Remove(); SelectGait(false);r3Failed=false;
    }
    TraceLanding();
    const bool down=(GetAsyncKeyState('Y') & 0x8000)!=0 || (zinput && zinput->KeyPressed(KEY_Y));
    state.release(down);
    if (!Context()) {disabledBrakeSince=0;disabledBrakeModel=nullptr;return;} // do not churn overlays because of focus, pause, dialogue or an inventory
    if (ClimbBusy(player->GetModel())) return;
    AfterClimbAdvance(player->GetModel());
    SyncWade();
    auto* model=player->GetModel();
    const bool potion=PotionActive(model);
    bool namedPotion=false;
    if (model) for (int i=1;i<model->modelProtoList.GetNumInList();++i)
        if (NamedPrototype(model->modelProtoList[i],"HUMANS_SPRINT")) namedPotion=true;
    if (namedPotion && !potion && !potionMismatchLogged) {
        potionMismatchLogged=true;
        for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
            auto* p=model->modelProtoList[i];if(!NamedPrototype(p,"HUMANS_SPRINT"))continue;
            const auto* r=ProtoAni(p,"S_RUNL");const auto* a=ProtoAni(p,"T_RUN_2_RUNL");const auto* b=ProtoAni(p,"T_RUNL_2_RUN");
            char msg[196]{};std::snprintf(msg,sizeof(msg),"native potion graph mismatch: run=%d/%.1f start=%d/%.1f stop=%d/%.1f; native fallback",r?r->numFrames:-1,r?r->fpsRate:0.f,a?a->numFrames:-1,a?a->fpsRate:0.f,b?b->numFrames:-1,b?b->fpsRate:0.f);Log(msg);
        }
    }
    if (!namedPotion) potionMismatchLogged=false;
    if (!potion) r3Failed=false;
    const auto requested=G2NRSprint::DesiredGait(state.enabled,potion,r3Failed,false);
    const bool wantR3=requested==G2NRSprint::Gait::R3;
    if (gaitR3!=wantR3) {
        // Keep pose and prototype ownership coherent until the prior mode can
        // safely detach. Never have both run overlays installed simultaneously.
        if (AnyLandOwned(model)) {
            if (!G2NRSprint::CanSwitch(true,MovementSafe(),ClimbBusy(model)||LandingActive(model)||WadeBusy(model)||WadeNativeBusy(model))) return;
            if (!RecoverDisabledBrake(model)) RemoveWhenGrounded(wantR3?"potion started":"potion expired");
            model=player->GetModel();
            if (AnyLandOwned(model)) return;
        }
        SelectGait(wantR3);
    }
    if (!MotionEnabled() || state.saving) {
        if (!RecoverDisabledBrake(model)) RemoveWhenGrounded("disabled");
        return;
    }
    disabledBrakeSince=0;disabledBrakeModel=nullptr;
    if (!MovementSafe()) {
        auto* ai=player->GetAnictrl();
        const int mode=player->GetWeaponMode();
        // Keep loaded while the hero casts, jumps, interacts or temporarily
        // changes gait; only suspend for other weapon modes / actual water.
        const bool incompatibleWeapon=(mode!=NPC_WEAPON_NONE && mode!=NPC_WEAPON_MAG)
            || (mode==NPC_WEAPON_NONE && (player->GetLeftHand() || player->GetRightHand()));
        if (incompatibleWeapon || (ai && ai->GetActionMode()>=ANI_ACTION_WATERWALK)) RemoveWhenGrounded(incompatibleWeapon?"weapon":"water");
        return;
    }
    if (!Compatible(model)) {
        RemoveWhenGrounded("unsupported");
        if (!loggedUnsupported) { Log("unsupported model hierarchy; sprint suspended"); loggedUnsupported=true; }
        return;
    }
    if (ConflictingRunOverlay(model)) { RemoveWhenGrounded("conflicting animation overlay"); return; }
    if (OwnOverlay(*player) && ModelHasOwn(model)) { SyncLanding(model); SyncFall(player->GetModel()); SyncClimb(player->GetModel()); SyncMidClimb(player->GetModel()); SyncLowClimb(player->GetModel()); return; }
    RemoveLanding();
    if (OwnOverlay(*player)) RemoveOwned(Overlay);
    const bool applied=ApplyOwned(Overlay);
    auto* installed=player->GetModel();
    bool selected=false;
    if (applied && OwnOverlay(*player) && ModelHasOwn(installed)) {
        auto* run=TurnRun(installed,player->GetWeaponMode()==NPC_WEAPON_MAG);
        selected=run && installed->GetAniFromAniID(run->aniID)==run;
    }
    if (!selected) {
        if (gaitR3) r3Failed=true; else state.enabled=false;
        Remove(); Log("overlay application failed or not selected; native fallback");
    } else { Log(gaitR3?"R3 potion overlay applied":"R1 Final Y overlay applied"); SyncLanding(player->GetModel()); SyncFall(player->GetModel()); SyncClimb(player->GetModel()); SyncMidClimb(player->GetModel()); SyncLowClimb(player->GetModel()); }
}
int __fastcall HandleY(oCGame*,void*,int);
auto KeyHook=Union::CreateHook(SIGNATURE_OF(&oCGame::HandleEvent),&HandleY,Union::HookType::Hook_Detours);
int __fastcall HandleY(oCGame* game,void* edx,int key) {
    if (game!=ogame || key!=KEY_Y || !Context()
        || ((GetAsyncKeyState(VK_MENU)|GetAsyncKeyState(VK_SHIFT)|GetAsyncKeyState(VK_CONTROL))&0x8000))
        return KeyHook(game,edx,key);
    if (knownHero!=player || knownWorld!=player->GetHomeWorld()) {
        disabledBrakeSince=0;disabledBrakeModel=nullptr;
        state.reset(); knownHero=player; knownWorld=player->GetHomeWorld(); loggedUnsupported=false; landOverlayFailed=false; fallOverlayFailed=false; wadeOverlayFailed=false;
    }
    if (state.press()) {
        Log(state.enabled?"Y: R1 enabled (potion overrides)":"Y: R1 disabled (potion overrides)");
        if(state.enabled) U2StartTrace();
    }
    return TRUE;
}
// Speed the player's native surface swim cycle without replacing its animation
// prototype. Native animation IDs and transition graph therefore remain intact.
// No raw channel enumeration or persistent writes to shared animation prototypes.
bool ActiveByName(zCModel* model,const char* name) {
    const int id=model->GetAniIDFromAniName(zSTRING(name));
    if (id<0) return false;
    auto* ani=model->GetAniFromAniID(id);
    return ani && Eq(ani->aniName,name) && model->IsAniActive(ani);
}
// The native short-fall landing is selected by oCAniCtrl_Human and passed
// into zCAIPlayer::LandAndStartAni(zCModelAni*) at 0x00511BC0. The native
// caller looks up T_FALLDN_2_STAND (0x006B5B12 etc.) and then asks for the
// original active ID to set its next animation. A distinct named clip
// already has its own next animation; the caller's absent-original-ID
// check returns normally. Native LandAndStartAni still performs physics.
bool ForwardHeld() {
    if (!zinput) return false;
    zCArray<unsigned short> bindings;
    zinput->GetBinding(zLOGICKEY_UP,bindings);
    for (int i=0;i<bindings.GetNumInList();++i) {
        if (bindings[i] && zinput->KeyPressed(bindings[i])) return true;
    }
    return false;
}
// Native WalkCycle 0x69B021 calls _Stand (0x6B7490) when forward/back
// input has been released. _Stand checks the RUN loop, not the preceding
// start transition, so a long authored start otherwise finishes and triggers
// a full-speed brake even after a tap. Preserve native control/physics;
// only interrupt our exact R3 start, with the native same-layer stand fade.
// 0x57B291..0x57B3E5 handles default StartAni and native FadeOutAni.
// 0x57C85B/0x57CA09 suppresses automatic successor of a fading channel.
void __fastcall StandR3(oCAniCtrl_Human*,void*);
auto StandR3Hook=Union::CreateHook(SIGNATURE_OF(&oCAniCtrl_Human::_Stand),&StandR3,Union::HookType::Hook_Detours);
void __fastcall StandR3(oCAniCtrl_Human* ai,void* edx) {
    StandR3Hook(ai,edx);
    if (!gaitR3 || !ai || !player || ai!=player->GetAnictrl() || ai->vob!=player || !Context() || !zinput) return;
    auto* model=player->GetModel();
    if (!model || ai->model!=model || !Compatible(model) || !OwnOverlay(*player)
        || !PotionActive(model) || ai->state!=zCAIPlayer::zMV_STATE_STAND
        || ai->aboveFloor < -20.f || ai->aboveFloor > 20.f || ai->waterLevel!=0
        || ai->walkmode!=ANI_WALKMODE_RUN || player->GetInteractMob() || player->interactItem
        || ClimbBusy(model) || LandingActive(model) || BrakingActive(model) || WadeBusy(model) || WadeNativeBusy(model)) return;
    const int bs=player->GetBodyState(),body=bs&BS_ONLY_STATE;
    if ((bs&BS_MOD_ACTIVE) || (body!=BS_RUN && body!=BS_SPRINT && body!=BS_STAND)) return;
    const int action=ai->GetActionMode();
    if (action!=ANI_ACTION_RUN && action!=ANI_ACTION_STAND) return;
    const int mode=player->GetWeaponMode();
    const bool mag=mode==NPC_WEAPON_MAG;
    if (!mag && (mode!=NPC_WEAPON_NONE || player->GetLeftHand() || player->GetRightHand())) return;
    const bool forward=ForwardHeld() || zinput->GetState(zLOGICKEY_UP)>.5f;
    const bool other=zinput->GetState(zLOGICKEY_DOWN)>.5f || zinput->GetState(zLOGICKEY_STRAFELEFT)>.5f || zinput->GetState(zLOGICKEY_STRAFERIGHT)>.5f;
    if (forward || other) return;
    zCModelAni* start=nullptr;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* p=model->modelProtoList[i];
        if (NamedPrototype(p,"G2NR_SPRINT_R3")) {
            start=const_cast<zCModelAni*>(ProtoAni(p,mag?"T_MAGRUN_2_MAGRUNL":"T_RUN_2_RUNL"));break;
        }
    }
    if (!start || start->aniID!=ai->_t_walk_2_walkl || model->GetAniFromAniID(start->aniID)!=start) return;
    auto* active=model->GetActiveAni(start);
    if (!active || active->protoAni!=start || !G2NRSprint::CancelR3Start(gaitR3,!forward,other,true,true,
        active->isFadingOut!=0,active->actFrame,start->numFrames,start->fpsRate)) return;
    auto* stand=model->GetAniFromAniID(ai->_s_walk);
    if (!stand || !Eq(stand->aniName,mag?"S_MAGRUN":"S_RUN") || stand->aniType!=zMDL_ANI_TYPE_NORMAL
        || stand->layer!=start->layer || stand->aniFlags.flagEndSync || stand->aniFlags.flagFly) return;
    // Do not write animation prototypes, change frames or move the actor.
    // Default start supplies a blend from the current pose, rather than a
    // forced cut. Reacquire channels after StartAni (native can recycle them).
    const float frame=active->actFrame;
    model->StartAni(stand,zCModel::zMDL_STARTANI_DEFAULT);
    auto* standing=model->GetActiveAni(stand);
    if (!standing || standing->protoAni!=stand || standing->isFadingOut) return;
    active=model->GetActiveAni(start);
    if (active && active->protoAni==start && !active->isFadingOut) model->FadeOutAni(active);
    char msg[128]{};
    std::snprintf(msg,sizeof(msg),"R3 W release: canceled start at frame=%.2f via native stand blend",frame);Log(msg);
}
// The two calls at 0x6954C7 and 0x699894 start the native high pull via
// oCAniCtrl_Human::StartAni( t_hang_2_stand, _s_walk ). Keep the original
// continuation unless a confirmed C3 pull reaches its last frames with W held.
int __fastcall StartClimb(oCAniCtrl_Human*,void*,int,int);
auto ClimbStartHook=Union::CreateHook(SIGNATURE_OF(&oCAniCtrl_Human::StartAni),&StartClimb,Union::HookType::Hook_Detours);
bool CanContinueClimb(oCAniCtrl_Human* ai,zCModel* model) {
    return ai && model && player && ai==player->GetAnictrl() && ai->model==model && ai->vob==player
        && ClimbPresent(model) && Compatible(model) && MotionEnabled() && !climb.failed && Context()
        && !LowBusy(model)
        && ForwardHeld() && ai->waterLevel==0 && player->GetWeaponMode()==NPC_WEAPON_NONE
        && !player->GetLeftHand() && !player->GetRightHand() && !player->GetInteractMob() && !player->interactItem
        && !(player->GetBodyState()&BS_MOD_ACTIVE) && OwnOverlay(*player) && ModelHasOwn(model);
}
int __fastcall StartClimb(oCAniCtrl_Human* ai,void* edx,int id,int next) {
    auto* model=ai?ai->model:nullptr;
    if (player && ai && ai==player->GetAnictrl() && id==ai->t_hang_2_stand && MotionEnabled()) {
        char msg[240]{};const auto* selected=model?model->GetAniFromAniID(id):nullptr;
        std::snprintf(msg,sizeof(msg),"C5 native high request: prepared=%d W=%d ctx=%d ledge=%d hang=%d body=%d water=%d weapon=%d next=%d expected=%d selectedFrames=%d",ClimbPresent(model),ForwardHeld(),Context(),ai->GetFoundLedge()!=0,model&&ActiveByName(model,"S_HANG"),player->GetBodyState()&BS_ONLY_STATE,ai->waterLevel,player->GetWeaponMode(),next,ai->_s_walk,selected?selected->numFrames:-1);Log(msg);
    }
    if (!player || !ai || ai!=player->GetAnictrl() || !ClimbPresent(model) || id!=climb.pullID)
        return ClimbStartHook(ai,edx,id,next);
    if (model->IsAniActive(climb.pull)) return 1;
    if (!model->IsAniActive(climb.exit)) AfterClimbAdvance(model);
    if (!CanContinueClimb(ai,model) || next!=ai->_s_walk || !ai->GetFoundLedge()
        || !ActiveByName(model,"S_HANG") || model->IsAniActive(climb.exit)
        || model->GetAniFromAniID(id)!=ProtoAni(model->modelProtoList[0],"T_HANG_2_STAND"))
        return ClimbStartHook(ai,edx,id,next);
    if (!ClimbSlot(climb.pullID,climb.pull,true) || model->GetAniFromAniID(id)!=climb.pull) {ClimbSlot(climb.pullID,climb.pull,false);climb.failed=true;return ClimbStartHook(ai,edx,id,next);}
    climb.loggedExit=false;climb.lastDecision=-1;climb.exitGate.reset();
    const int result=ClimbStartHook(ai,edx,id,next);
    if (model->IsAniActive(climb.pull)) Log("C3 high pull started; native ledge correction active");
    else {ClimbSlot(climb.pullID,climb.pull,false);Log("C3 high pull not started; native fallback");if (!result) return ClimbStartHook(ai,edx,id,next);}
    return result;
}
void BeforeClimbAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !ClimbPresent(model)) return;
    auto* ai=player->GetAnictrl();
    auto* active=model->GetActiveAni(climb.pull);
    auto* running=model->GetActiveAni(climb.exit);
    if (active && !active->isFadingOut) {
        // Both candidate clips share the root/pose at C3 frame 61. The
        // end transition itself is still native; no extra root delta in MF.
        const bool can=CanContinueClimb(ai,model);
        const bool ledge=can&&ai->GetFoundLedge();
        const bool nearTerminal=active->actFrame>=53.f;
        const bool space=nearTerminal&&ledge&&ai->CheckEnoughSpaceMoveForward(1);
        const float delta=ztimer?ztimer->frameTimeFloatSecs*climb.pull->fpsRate:0.f;
        // LerpFeetToTarget (0x6B3957..0x6B396D) explicitly clears the
        // found ledge after the final correction. This is completion, not
        // cancellation. Retain the last checked permission only at this
        // same active pull's terminal frame, while W/context remain valid.
        const bool ready=climb.exitGate.update(active->actFrame,climb.pull->numFrames-1.f,delta,can,ledge,space);
        if (nearTerminal) {
            const int bits=(can?1:0)|(ledge?2:0)|(space?4:0)|(ready?8:0);
            if (bits!=climb.lastDecision) {
                climb.lastDecision=bits;char msg[220]{};
                std::snprintf(msg,sizeof(msg),"C5 decision: frame=%.2f ready=%d can=%d ledge=%d space=%d W=%d body=%d floor=%.2f water=%d",active->actFrame,ready,can,ledge,space,ForwardHeld(),player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f,ai?ai->waterLevel:-1);Log(msg);
                if (ready&&!ledge) Log("C5 terminal ledge clear: prior checked exit retained");
            }
        }
        if (ready && ClimbSlot(climb.exitID,climb.exit,true) && model->GetAniFromAniID(climb.exitID)==climb.exit) {
            active->nextAniOverride=climb.exit;
            active->blendOutOverride=zMDL_ANI_BLEND_OUT_ZERO;
        } else {
            if (active->nextAniOverride==climb.exit) {active->nextAniOverride=nullptr;active->blendOutOverride=climb.pull->blendOutSpeed;}
            if (!running) ClimbSlot(climb.exitID,climb.exit,false);
        }
    }
    if (running && running->nextAni && Eq(running->nextAni->aniName,"S_RUNL")) {
        // Resolve the exact currently active R3, not the root's vanilla loop.
        const int runID=model->GetAniIDFromAniName(zSTRING("S_RUNL"));
        if (runID>=0) {
            auto* run=model->GetAniFromAniID(runID);
            if (run && run->numFrames==RunFrames() && std::fabs(run->fpsRate-RunFPS())<.01f) running->nextAni=run;
        }
    }
}
void AfterClimbAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !ClimbPresent(model)) return;
    const bool pull=model->IsAniActive(climb.pull),exit=model->IsAniActive(climb.exit);
    if (!pull) ClimbSlot(climb.pullID,climb.pull,false);
    if (exit && !climb.loggedExit) {climb.loggedExit=true;Log("C5 ground exit started; native M. collision");}
    if (!pull && !exit) {
        climb.exitGate.reset();
        ClimbSlot(climb.exitID,climb.exit,false);
        if (climb.loggedExit) {climb.loggedExit=false;Log("C5 ground exit ended");}
        if (climb.lastDecision>=0) {climb.lastDecision=-1; auto* ai=player->GetAnictrl();auto* active=ai?ai->GetLayerAni(1):nullptr; char msg[180]{};std::snprintf(msg,sizeof(msg),"C5 post-transition: layer1=%s frame=%.2f body=%d floor=%.2f",active&&active->protoAni?active->protoAni->aniName.ToChar():"none",active?active->actFrame:-1.f,player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f);Log(msg);}
    }
}


bool CanContinueMid(oCAniCtrl_Human* ai,zCModel* model) {
    return ai && model && player && ai==player->GetAnictrl() && ai->model==model && ai->vob==player
        && MidPresent(model) && Compatible(model) && MotionEnabled() && !mid.failed && Context()
        && !HighClimbBusy(model) && !LowBusy(model) && ForwardHeld() && ai->waterLevel==0
        && ai->t_jumpupmid_2_stand==mid.pullID && player->GetWeaponMode()==NPC_WEAPON_NONE
        && !player->GetLeftHand() && !player->GetRightHand() && !player->GetInteractMob() && !player->interactItem
        && !(player->GetBodyState()&BS_MOD_ACTIVE) && OwnOverlay(*player) && ModelHasOwn(model);
}
zCModelAniActive* MidPrecursor(oCAniCtrl_Human* ai,zCModel* model) {
    if (!ai || !model || model->modelProtoList.GetNumInList()<1) return nullptr;
    auto* active=ai->GetLayerAni(1);
    if (!active || !active->protoAni || active->isFadingOut) return nullptr;
    auto* root=model->modelProtoList[0];
    for (auto* name : {"S_JUMPUPMID","T_RUNL_2_JUMPUPMID","T_RUNR_2_JUMPUPMID"}) {
        if (active->protoAni==ProtoAni(root,name)) return active;
    }
    return nullptr;
}
void CancelMidPreparation(zCModelAniActive* predecessor) {
    if (predecessor && predecessor->nextAniOverride==mid.pull) predecessor->nextAniOverride=nullptr;
    auto* model=player?player->GetModel():nullptr;
    if (MidPresent(model)) {
        auto* root=model->modelProtoList[0];
        for (auto* name : {"S_JUMPUPMID","T_RUNL_2_JUMPUPMID","T_RUNR_2_JUMPUPMID"}) {
            auto* proto=const_cast<zCModelAni*>(ProtoAni(root,name));
            auto* active=proto?model->GetActiveAni(proto):nullptr;
            if (active && active->nextAniOverride==mid.pull) active->nextAniOverride=nullptr;
        }
    }
    if (!MidSlot(mid.pullID,mid.pull,false)) mid.failed=true;
    midArmed=false;
}
bool BeforeMidAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !MidPresent(model)) return false;
    auto* ai=player->GetAnictrl();
    auto* active=model->GetActiveAni(mid.pull);
    auto* running=model->GetActiveAni(mid.exit);
    // Neither clip is active yet. Native S_JUMPUPMID automatically selects
    // T_JUMPUPMID_2_STAND; RUNL/R aliases share the same next clip.
    if (!active && !running) {
        auto* predecessor=MidPrecursor(ai,model);
        auto* native=ProtoAni(model->modelProtoList[0],MidPull);
        const bool intended=predecessor && native
            && (predecessor->nextAni==native || predecessor->nextAni==mid.pull
                || (!predecessor->nextAni && Eq(predecessor->protoAni->nextAniName,MidPull)))
            && (!predecessor->nextAniOverride || predecessor->nextAniOverride==native || predecessor->nextAniOverride==mid.pull);
        const bool ledge=intended && CanContinueMid(ai,model) && ai->GetFoundLedge();
        if (ledge && (midArmed || model->GetAniFromAniID(mid.pullID)==native)) {
            if (!MidSlot(mid.pullID,mid.pull,true) || model->GetAniFromAniID(mid.pullID)!=mid.pull) {
                CancelMidPreparation(predecessor);mid.failed=true;return false;
            }
            if (!midArmed) {
                midArmed=true;midLoggedPull=false;mid.loggedExit=false;mid.lastDecision=-1;mid.exitGate.reset();
                Log("M2 native mid precursor armed; native ledge correction retained");
            }
            predecessor->nextAniOverride=mid.pull;
            return true;
        }
        if (midArmed) CancelMidPreparation(predecessor);
        return false;
    }
    midArmed=false;
    if (active && !active->isFadingOut) {
        const bool can=CanContinueMid(ai,model);
        const bool ledge=can&&ai->GetFoundLedge();
        const bool nearTerminal=active->actFrame>=32.f;
        const bool space=nearTerminal&&ledge&&ai->CheckEnoughSpaceMoveForward(1);
        const float delta=ztimer?ztimer->frameTimeFloatSecs*mid.pull->fpsRate:0.f;
        const bool ready=mid.exitGate.update(active->actFrame,mid.pull->numFrames-1.f,delta,can,ledge,space);
        if (nearTerminal) {
            const int bits=(can?1:0)|(ledge?2:0)|(space?4:0)|(ready?8:0);
            if (bits!=mid.lastDecision) {
                mid.lastDecision=bits;char msg[220]{};
                std::snprintf(msg,sizeof(msg),"M2 decision: frame=%.2f ready=%d can=%d ledge=%d space=%d W=%d body=%d floor=%.2f water=%d",active->actFrame,ready,can,ledge,space,ForwardHeld(),player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f,ai?ai->waterLevel:-1);Log(msg);
                if (ready&&!ledge) Log("M2 terminal ledge clear: prior checked exit retained");
            }
        }
        if (ready && MidSlot(mid.exitID,mid.exit,true) && model->GetAniFromAniID(mid.exitID)==mid.exit) {
            active->nextAniOverride=mid.exit;
            active->blendOutOverride=zMDL_ANI_BLEND_OUT_ZERO;
        } else {
            if (active->nextAniOverride==mid.exit) {active->nextAniOverride=nullptr;active->blendOutOverride=mid.pull->blendOutSpeed;}
            if (!running) MidSlot(mid.exitID,mid.exit,false);
        }
    }
    if (running && running->nextAni && Eq(running->nextAni->aniName,"S_RUNL")) {
        const int runID=model->GetAniIDFromAniName(zSTRING("S_RUNL"));
        if (runID>=0) {
            auto* run=model->GetAniFromAniID(runID);
            if (run && run->numFrames==RunFrames() && std::fabs(run->fpsRate-RunFPS())<.01f) running->nextAni=run;
        }
    }
    return true;
}
void AfterMidAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !MidPresent(model)) return;
    const bool pull=model->IsAniActive(mid.pull),exit=model->IsAniActive(mid.exit);
    if (pull) {
        midArmed=false;
        if(!midLoggedPull) {midLoggedPull=true;Log("M2 mid pull started; native ledge correction active");}
    }
    if (!pull && !midArmed) MidSlot(mid.pullID,mid.pull,false);
    if (midArmed && !MidPrecursor(player->GetAnictrl(),model)) CancelMidPreparation(nullptr);
    if (exit && !mid.loggedExit) {mid.loggedExit=true;Log("M2 ground exit started; native M. collision");}
    if (!pull && !exit && !midArmed) {
        mid.exitGate.reset();MidSlot(mid.exitID,mid.exit,false);
        if (mid.loggedExit) {mid.loggedExit=false;Log("M2 ground exit ended");}
        if (midLoggedPull) {
            midLoggedPull=false;mid.lastDecision=-1;auto* ai=player->GetAnictrl();auto* active=ai?ai->GetLayerAni(1):nullptr;
            char msg[180]{};std::snprintf(msg,sizeof(msg),"M2 post-transition: layer1=%s frame=%.2f body=%d floor=%.2f",active&&active->protoAni?active->protoAni->aniName.ToChar():"none",active?active->actFrame:-1.f,player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f);Log(msg);
        }
    }
}

// CheckSpecialStates 0x6B4D34–0x6B4E8A handles low precursor/pull
// with native IDs a08/a0c/a10. Preserve native LerpFeetToTarget and
// nextAni; only set the active instance's scoped successor override.
bool CanContinueLow(oCAniCtrl_Human* ai,zCModel* model) {
    return ai && model && player && ai==player->GetAnictrl() && ai->model==model && ai->vob==player
        && LowPresent(model) && Compatible(model) && MotionEnabled() && !low.failed && Context()
        && !HighClimbBusy(model) && !MidBusy(model) && ForwardHeld() && ai->waterLevel==0
        && ai->t_jumpuplow_2_stand==low.pullID && player->GetWeaponMode()==NPC_WEAPON_NONE
        && !player->GetLeftHand() && !player->GetRightHand() && !player->GetInteractMob() && !player->interactItem
        && !(player->GetBodyState()&BS_MOD_ACTIVE) && OwnOverlay(*player) && ModelHasOwn(model);
}
zCModelAniActive* LowPrecursor(oCAniCtrl_Human* ai,zCModel* model) {
    if (!ai || !model || model->modelProtoList.GetNumInList()<1) return nullptr;
    auto* active=ai->GetLayerAni(1);
    if (!active || !active->protoAni || active->isFadingOut) return nullptr;
    auto* root=model->modelProtoList[0];
    for (auto* name : {"S_JUMPUPLOW","T_RUNL_2_JUMPUPLOW","T_RUNR_2_JUMPUPLOW"}) {
        if (active->protoAni==ProtoAni(root,name)) return active;
    }
    return nullptr;
}
void CancelLowPreparation(zCModelAniActive* predecessor) {
    if (predecessor && predecessor->nextAniOverride==low.pull) predecessor->nextAniOverride=nullptr;
    auto* model=player?player->GetModel():nullptr;
    if (LowPresent(model)) {
        auto* root=model->modelProtoList[0];
        for (auto* name : {"S_JUMPUPLOW","T_RUNL_2_JUMPUPLOW","T_RUNR_2_JUMPUPLOW"}) {
            auto* proto=const_cast<zCModelAni*>(ProtoAni(root,name));
            auto* active=proto?model->GetActiveAni(proto):nullptr;
            if (active && active->nextAniOverride==low.pull) active->nextAniOverride=nullptr;
        }
    }
    if (!LowSlot(low.pullID,low.pull,false)) low.failed=true;
    lowArmed=false;
}
bool BeforeLowAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !LowPresent(model)) return false;
    auto* ai=player->GetAnictrl();
    auto* active=model->GetActiveAni(low.pull);
    auto* running=model->GetActiveAni(low.exit);
    // Neither clip is active yet. Native S_JUMPUPLOW automatically selects
    // T_JUMPUPLOW_2_STAND; RUNL/R aliases share the same next clip.
    if (!active && !running) {
        auto* predecessor=LowPrecursor(ai,model);
        auto* native=ProtoAni(model->modelProtoList[0],LowPull);
        const bool intended=predecessor && native
            && (predecessor->nextAni==native || predecessor->nextAni==low.pull
                || (!predecessor->nextAni && Eq(predecessor->protoAni->nextAniName,LowPull)))
            && (!predecessor->nextAniOverride || predecessor->nextAniOverride==native || predecessor->nextAniOverride==low.pull);
        const bool ledge=intended && CanContinueLow(ai,model) && ai->GetFoundLedge();
        if (ledge && (lowArmed || model->GetAniFromAniID(low.pullID)==native)) {
            if (!LowSlot(low.pullID,low.pull,true) || model->GetAniFromAniID(low.pullID)!=low.pull) {
                CancelLowPreparation(predecessor);low.failed=true;return false;
            }
            if (!lowArmed) {
                lowArmed=true;lowLoggedPull=false;low.loggedExit=false;low.lastDecision=-1;low.exitGate.reset();
                Log("L2 native low precursor armed; native ledge correction retained");
            }
            predecessor->nextAniOverride=low.pull;
            return true;
        }
        if (lowArmed) CancelLowPreparation(predecessor);
        return false;
    }
    lowArmed=false;
    if (active && !active->isFadingOut) {
        const bool can=CanContinueLow(ai,model);
        const bool ledge=can&&ai->GetFoundLedge();
        const bool nearTerminal=active->actFrame>=10.f;
        const bool space=nearTerminal&&ledge&&ai->CheckEnoughSpaceMoveForward(1);
        const float delta=ztimer?ztimer->frameTimeFloatSecs*low.pull->fpsRate:0.f;
        const bool ready=low.exitGate.update(active->actFrame,low.pull->numFrames-1.f,delta,can,ledge,space);
        if (nearTerminal) {
            const int bits=(can?1:0)|(ledge?2:0)|(space?4:0)|(ready?8:0);
            if (bits!=low.lastDecision) {
                low.lastDecision=bits;char msg[220]{};
                std::snprintf(msg,sizeof(msg),"L2 decision: frame=%.2f ready=%d can=%d ledge=%d space=%d W=%d body=%d floor=%.2f water=%d",active->actFrame,ready,can,ledge,space,ForwardHeld(),player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f,ai?ai->waterLevel:-1);Log(msg);
                if (ready&&!ledge) Log("L2 terminal ledge clear: prior checked exit retained");
            }
        }
        if (ready && LowSlot(low.exitID,low.exit,true) && model->GetAniFromAniID(low.exitID)==low.exit) {
            active->nextAniOverride=low.exit;
            active->blendOutOverride=zMDL_ANI_BLEND_OUT_ZERO;
        } else {
            if (active->nextAniOverride==low.exit) {active->nextAniOverride=nullptr;active->blendOutOverride=low.pull->blendOutSpeed;}
            if (!running) LowSlot(low.exitID,low.exit,false);
        }
    }
    if (running && running->nextAni && Eq(running->nextAni->aniName,"S_RUNL")) {
        const int runID=model->GetAniIDFromAniName(zSTRING("S_RUNL"));
        if (runID>=0) {
            auto* run=model->GetAniFromAniID(runID);
            if (run && run->numFrames==RunFrames() && std::fabs(run->fpsRate-RunFPS())<.01f) running->nextAni=run;
        }
    }
    return true;
}
void AfterLowAdvance(zCModel* model) {
    if (!player || model!=player->GetModel() || !LowPresent(model)) return;
    const bool pull=model->IsAniActive(low.pull),exit=model->IsAniActive(low.exit);
    if (pull) {
        lowArmed=false;
        if(!lowLoggedPull) {lowLoggedPull=true;Log("L2 low pull started; native ledge correction active");}
    }
    if (!pull && !lowArmed) LowSlot(low.pullID,low.pull,false);
    if (lowArmed && !LowPrecursor(player->GetAnictrl(),model)) CancelLowPreparation(nullptr);
    if (exit && !low.loggedExit) {low.loggedExit=true;Log("L2 ground exit started; native M. collision");}
    if (!pull && !exit && !lowArmed) {
        low.exitGate.reset();LowSlot(low.exitID,low.exit,false);
        if (low.loggedExit) {low.loggedExit=false;Log("L2 ground exit ended");}
        if (lowLoggedPull) {
            lowLoggedPull=false;low.lastDecision=-1;auto* ai=player->GetAnictrl();auto* active=ai?ai->GetLayerAni(1):nullptr;
            char msg[180]{};std::snprintf(msg,sizeof(msg),"L2 post-transition: layer1=%s frame=%.2f body=%d floor=%.2f",active&&active->protoAni?active->protoAni->aniName.ToChar():"none",active?active->actFrame:-1.f,player->GetBodyState()&BS_ONLY_STATE,ai?ai->aboveFloor:-999.f);Log(msg);
        }
    }
}


// Magic fall clips end on the exact R1 magic gait phase zero. ZenGin
// sets the successor of the original T_FALLDN_2_STAND ID in CheckFallStates,
// not the redirected T_FALLDN_2_RUNL ID. Rebind the *active instance* to
// the exact currently selected run/brake, instead of trusting a cached
// prototype successor or starting an animation independently of the input.
zCModelAni* MagicExitTarget(zCModel* model,bool forward) {
    if(!model||gaitR3||!Compatible(model)||ConflictingRunOverlay(model))return nullptr;
    const char* name=forward?"S_MAGRUNL":"T_MAGRUNL_2_MAGRUN";
    const int id=model->GetAniIDFromAniName(zSTRING(name));if(id<0)return nullptr;
    auto* a=model->GetAniFromAniID(id);
    if(!a||!Eq(a->aniName,name)||a->aniType!=zMDL_ANI_TYPE_NORMAL||
       a->numFrames!=(forward?33:26)||std::fabs(a->fpsRate-50.f)>.01f)return nullptr;
    for(int i=1;i<model->modelProtoList.GetNumInList();++i)
        if(OwnPrototype(model->modelProtoList[i])&&ProtoAni(model->modelProtoList[i],name)==a)return a;
    return nullptr;
}
void SyncMagicFallSuccessor(zCModel* model) {
    if(!model||!player||model!=player->GetModel()||player->GetWeaponMode()!=NPC_WEAPON_MAG||
        !MotionEnabled()||gaitR3||changingWorld||shuttingDown||state.saving||!Context())return;
    if(!MagicExitTarget(model,true)||!MagicExitTarget(model,false))return;
    for(int i=1;i<model->modelProtoList.GetNumInList();++i){
        auto* p=model->modelProtoList[i];
        if(!NamedPrototype(p,"G2NR_SPRINT_MFALL")&&!NamedPrototype(p,"G2NR_SPRINT_MFAITH"))continue;
        auto* ani=const_cast<zCModelAni*>(ProtoAni(p,"T_FALLDN_2_RUNL"));
        if(!ani||ani->numFrames!=49||!Eq(ani->nextAniName,"S_MAGRUNL"))continue;
        auto* active=model->GetActiveAni(ani);
        if(!active||active->protoAni!=ani||active->isFadingOut||!std::isfinite(active->actFrame))continue;
        const bool back=zinput&&zinput->GetState(zLOGICKEY_DOWN)>.5f;
        const bool strafe=zinput&&(zinput->GetState(zLOGICKEY_STRAFELEFT)>.5f||zinput->GetState(zLOGICKEY_STRAFERIGHT)>.5f);
        const bool run=G2NRSprint::fallpose::magicForwardExit(ForwardHeld(),back,strafe);
        auto* want=MagicExitTarget(model,run);if(!want)return;
        // Never replace a foreign/scripted successor. Only select the
        // normal/magic run, idle, or matching magic brake from this fall.
        const auto recognised=[](const zCModelAni* a){return !a||Eq(a->aniName,"S_RUNL")||Eq(a->aniName,"S_RUN")||
            Eq(a->aniName,"S_MAGRUN")||Eq(a->aniName,"S_MAGRUNL")||Eq(a->aniName,"T_MAGRUNL_2_MAGRUN");};
        if(!recognised(active->nextAniOverride)||!recognised(active->nextAni))return;
        if(active->nextAni!=want||active->nextAniOverride!=want){
            active->nextAni=want;
            active->nextAniOverride=want;
            char msg[160]{};std::snprintf(msg,sizeof(msg),"magic fall successor: %s phase=%.2f W=%d",want->aniName.ToChar(),active->actFrame,run);Log(msg);
        }
        if(FallPoseIdentity(model)){fallPose.magicExitObserved=true;fallPose.magicExitClip=want;}
        return;
    }
    if(FallPoseIdentity(model)&&fallPose.magicExitObserved){
        auto* l=player->GetAnictrl()->GetLayerAni(1);
        if(l&&l->protoAni&&!Eq(l->protoAni->aniName,"T_FALLDN_2_RUNL")){
            char msg[180]{};std::snprintf(msg,sizeof(msg),"magic fall actual successor: expected=%s actual=%s phase=%.2f W=%d",
                fallPose.magicExitClip?fallPose.magicExitClip->aniName.ToChar():"none",l->protoAni->aniName.ToChar(),l->actFrame,ForwardHeld());Log(msg);
            fallPose.magicExitObserved=false;fallPose.magicExitClip=nullptr;
        }
    }
}
// The native caller is still responsible for collision correction and impact.
// If it has already started the original stand landing but keeps calling
// LandAndStartAni because S_FALLDN remains active on solid ground, retire
// only that exact obsolete hold after independent ground/velocity checks.
void RecoverMagicGroundHold(zCAIPlayer* ai,zCModelAni* native,zCModelAni* selected) {
    if(!ai||!native||native!=selected||!player||ai!=player->GetAnictrl()||
       ai->vob!=player||player->GetWeaponMode()!=NPC_WEAPON_MAG||ForwardHeld()||
       !MotionEnabled()||!Context()||!ztimer||state.saving||changingWorld||shuttingDown)return;
    auto* model=player->GetModel();
    if(!model||!FallPoseIdentity(model)||!fallPose.holdSeen||fallPose.groundedRecovery||
       !fallPose.hold||!Eq(native->aniName,"T_FALLDN_2_STAND")||
       ProtoAni(model->modelProtoList[0],"T_FALLDN_2_STAND")!=native||
       model->GetAniFromAniID(native->aniID)!=native||!FallPoseAllowed(model))return;
    ++fallPose.nativeStandCalls;
    const auto* stand=model->GetActiveAni(native);
    auto* hold=model->GetActiveAni(fallPose.hold);
    const bool standActive=stand&&stand->protoAni==native&&!stand->isFadingOut;
    const bool holdActive=hold&&hold->protoAni==fallPose.hold;
    const auto* object=player->GetCollisionObject();
    const zCCollObjectCharacter* cc=nullptr;
    if(object){const auto* cls=object->GetCollObjClass();
        if(cls==zCCollObjectCharacter::S_GetCollObjClass()||cls==&oCCollObjectCharacter::s_oCollObjClass)
            cc=static_cast<const zCCollObjectCharacter*>(object);}
    const auto* spatial=cc?&cc->m_oSpatialState:nullptr;
    const bool staticFloor=spatial&&!spatial->m_bIsUninited&&spatial->m_poFloorPoly&&!spatial->m_bFloorIsVob&&
        !cc->m_oInterferenceReport.blocking.floorTooSteepUp&&!cc->m_oInterferenceReport.blocking.floorTooSteepDown&&ai->waterLevel==0;
    const double gap=staticFloor?double(ai->feetY)-spatial->m_fFloorY:999999.;
    const auto now=static_cast<std::uint32_t>(ztimer->totalTime);
    const bool observation=fallPose.observation.valid&&now-fallPose.observation.ms<=100u;
    if(fallPose.nativeStandCalls<=3||fallPose.nativeStandCalls%15==0){
        auto* l=player->GetAnictrl()->GetLayerAni(1);
        char msg[290]{};std::snprintf(msg,sizeof(msg),"magic native stand #%u repeat=%u stand=%d hold=%d layer=%s phase=%.2f static=%d floor=%.2f feet=%.2f up=%.1f horiz=%.1f obs=%d",
            fallPose.serial,fallPose.nativeStandCalls,standActive,holdActive,l&&l->protoAni?l->protoAni->aniName.ToChar():"none",l?l->actFrame:-1.f,
            staticFloor,ai->aboveFloor,gap,fallPose.observation.up,fallPose.observation.horizontal,observation);Log(msg);
    }
    if(!observation||!G2NRSprint::fallpose::magicGroundedRepeat(fallPose.nativeStandCalls,standActive,holdActive,staticFloor,
        ai->aboveFloor,gap,fallPose.observation.up,fallPose.observation.horizontal))return;
    fallPose.groundedRecovery=true;UndoFall(model);fallPose.airScope=false;
    model->StopAni(fallPose.hold);
    Log("magic native stand recovery: stopped only obsolete grounded S_FALLDN");
}

zCModelAni* MovingFall(zCAIPlayer* ai,zCModelAni* native) {
    if (!MotionEnabled() || state.saving || !native || !Eq(native->aniName,"T_FALLDN_2_STAND")
        || !player || ai!=player->GetAnictrl() || ai->vob!=player || !Context() || !ForwardHeld()
        || player->GetInteractMob() || player->interactItem || ai->waterLevel!=0) return native;
    auto* model=player->GetModel();
    const int mode=player->GetWeaponMode();
    if (!model || ai->model!=model || !Compatible(model) || !OwnOverlay(*player)
        || !ModelHasOwn(model) || !HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND"))
        || (mode!=NPC_WEAPON_NONE && mode!=NPC_WEAPON_MAG)
        || (mode==NPC_WEAPON_NONE && (player->GetLeftHand() || player->GetRightHand()))
        || (player->GetBodyState() & BS_MOD_ACTIVE) || !ActiveByName(model,"S_FALLDN")) return native;
    // Remain conservative if another mod has changed this graph or the
    // original stand landing. Acrobatic / damaging FALLEN paths are native.
    if (DetectLandingVariant(model)!=LandVariant::Normal || ConflictingRunOverlay(model)
        || ProtoAni(model->modelProtoList[0],"T_FALLDN_2_STAND")!=native) return native;
    const bool mag=mode==NPC_WEAPON_MAG;
    if(mag&&!gaitR3)return native; // RecordFallLanding selects hidden magic slot.
    const char* expectedOverlay=mag?MagFallOverlay:FallOverlay;
    const char* expectedProto=ModeProto(mag?"G2NR_SPRINT_MFALL":"G2NR_SPRINT_FALL");
    const char* otherProto=ModeProto(mag?"G2NR_SPRINT_FALL":"G2NR_SPRINT_MFALL");
    if (fallOverlayFailed || !HasOverlay(*player,expectedOverlay) || !HasLandingModel(model,expectedProto)) {
        Log("moving fall rejected: expected overlay unavailable"); return native;
    }
    // Since 0.4.34 normal R1 keeps magic V6 resident but hidden. Mere
    // presence of that sparse prototype must not disable every normal fall.
    // Still reject visible, failed, foreign or duplicate opposite overlays.
    for(int i=1;i<model->modelProtoList.GetNumInList();++i){
        auto* proto=model->modelProtoList[i];
        if(!NamedPrototype(proto,otherProto))continue;
        bool hidden=false;
        if(!gaitR3&&!mag)for(auto& v:nativeFallVariants){
            if(v.kind==NativeFallKind::MagicV6&&v.magic&&
               G2NRSprint::nativeFallSlotHidden(v.slot,proto)&&!v.pending&&!v.inStart&&!NativeVariantActive(model,v))
                hidden=true;
        }
        if(!hidden){Log("moving fall rejected: active or unknown opposite overlay");return native;}
    }
    const char* name="T_FALLDN_2_RUNL";
    const char* next=mag?"S_MAGRUNL":"S_RUNL";
    const int id=model->GetAniIDFromAniName(zSTRING(name));
    if (id<0) return native;
    auto* replacement=model->GetAniFromAniID(id);
    if(auto* variant=NativeFallVariantFor(model,replacement);variant&&variant->magic==mag&&(variant->pending||variant->inStart||NativeVariantActive(model,*variant)))return replacement;
    bool ownsReplacement=false;
    for (int i=1;i<model->modelProtoList.GetNumInList();++i) {
        auto* proto=model->modelProtoList[i];
        if (NamedPrototype(proto,expectedProto) && ProtoAni(proto,name)==replacement) ownsReplacement=true;
    }
    if (!ownsReplacement || !replacement || !Eq(replacement->aniName,name) || !Eq(replacement->nextAniName,next)
        || replacement->aniType!=zMDL_ANI_TYPE_NORMAL || replacement->numFrames!=FallFrames()
        || std::fabs(replacement->fpsRate-50.f)>.01f) return native;
    Log(mode==NPC_WEAPON_MAG?"moving fall landing (magic)":"moving fall landing (normal)");
    return replacement;
}
void __fastcall LandAndStart(zCAIPlayer*,void*,zCModelAni*);
auto FallLandingHook=Union::CreateHook(SIGNATURE_OF(static_cast<void(zCAIPlayer::*)(zCModelAni*)>(&zCAIPlayer::LandAndStartAni)),
    &LandAndStart,Union::HookType::Hook_Detours);
void __fastcall LandAndStart(zCAIPlayer* ai,void* edx,zCModelAni* native) {
    auto* selected=ai?MovingFall(ai,native):native;
    selected=RecordFallLanding(ai,native,selected);
    if (selected==native && native && ai && player && ai==player->GetAnictrl()
        && MotionEnabled() && Eq(native->aniName,"T_FALLDN_2_STAND")) {
        char msg[160]{};
        auto* model=player->GetModel();
        std::snprintf(msg,sizeof(msg),"native short fall: forward=%d fallHold=%d overlay=%d body=%d water=%d",
            ForwardHeld()?1:0,model&&ActiveByName(model,"S_FALLDN")?1:0,
            model&&HasLandingModel(model,ModeProto("G2NR_SPRINT_LAND"))?1:0,
            player->GetBodyState() & BS_ONLY_STATE,ai->waterLevel);
        Log(msg);
    }
    if(ai&&player&&ai==player->GetAnictrl()&&ai->vob==player&&player->GetWeaponMode()==NPC_WEAPON_MAG&&
       fallPose.landingEventLogged&&FallPoseIdentity(player->GetModel())){UndoFall(player->GetModel());fallPose.airScope=false;}
    auto* v=player&&ai&&ai==player->GetAnictrl()&&ai->vob==player?NativeFallVariantFor(player->GetModel(),selected):nullptr;
    if(v)++v->inStart;
    FallLandingHook(ai,edx,selected);
    if(ai&&player&&ai==player->GetAnictrl()&&ai->vob==player){
        SyncMagicFallSuccessor(player->GetModel());RecoverMagicGroundHold(ai,native,selected);
    }
    if(v){
        --v->inStart;
        auto* model=player&&ai&&ai==player->GetAnictrl()&&ai->vob==player?player->GetModel():nullptr;
        if(NativeVariantActive(model,*v)){
            if(!v->started){v->started=true;char msg[160]{};std::snprintf(msg,sizeof(msg),"native variant active: %s frames=%d",v->name,selected->numFrames);Log(msg);}
        }else if(!v->inStart&&VariantPresent(model,*v)){
            // Never call native LandAndStart twice to recover; the engine
            // already processed impact/physics. Immediately restore V6 lookup.
            if(!v->slot.set(false))v->slot.failed=true;
            v->started=false;Log("native variant not started; hidden slot restored");
        }
        if(!v->inStart)v->pending=false;
    }
}
bool FastSurfaceSwim(zCModel* model) {
    if (!state.enabled || !player || model!=player->GetModel() || !Context()
        || !Compatible(model) || player->GetWeaponMode()!=NPC_WEAPON_NONE
        || player->GetLeftHand() || player->GetRightHand()
        || player->GetInteractMob() || player->interactItem) return false;
    const auto* ai=player->GetAnictrl();
    const int bs=player->GetBodyState();
    if (!ai || ai->GetActionMode()!=ANI_ACTION_SWIM || (bs & BS_MOD_ACTIVE)
        || (bs & BS_ONLY_STATE)!=BS_SWIM || OwnOverlay(*player) || ModelHasOwn(model)) return false;
    if (!ActiveByName(model,"S_SWIMF")) return false;
    // Leave all entry/exit/dive blends at their native playback rate even
    // when the surface clip is still fading out.
    return !ActiveByName(model,"T_SWIM_2_DIVE") && !ActiveByName(model,"T_SWIMF_2_DIVE")
        && !ActiveByName(model,"T_SWIMF_2_SWIM") && !ActiveByName(model,"T_SWIMF_2_WALKWL")
        && !ActiveByName(model,"T_SWIM_2_SWIMF") && !ActiveByName(model,"T_WALKWL_2_SWIMF")
        && !ActiveByName(model,"T_SWIM_2_HANG");
}
// Only the hero's original forward wading cycle is accelerated. Water
// depth/transition decisions remain entirely native; do not stack another
// animation override (including the vanilla speed-potion waterwalk).
bool FastWade(zCModel* model) {
    if (!state.enabled || !player || model!=player->GetModel() || !Context()
        || !Compatible(model) || WadeModel(model) || HasOverlay(*player,WadeOverlay) || !ForwardHeld()
        || player->GetWeaponMode()!=NPC_WEAPON_NONE
        || player->GetLeftHand() || player->GetRightHand()
        || player->GetInteractMob() || player->interactItem) return false;
    const auto* ai=player->GetAnictrl();
    const int bs=player->GetBodyState();
    if (!ai || ai->GetActionMode()!=ANI_ACTION_WATERWALK
        || (ai->waterLevel!=1 && ai->waterLevel!=2) || (bs & BS_MOD_ACTIVE)
        || OwnOverlay(*player) || ModelHasOwn(model)) return false;
    const int id=model->GetAniIDFromAniName(zSTRING("S_WALKWL"));
    if (id<0) return false;
    auto* ani=model->GetAniFromAniID(id);
    if (!ani || ani!=ProtoAni(model->modelProtoList[0],"S_WALKWL")
        || !Eq(ani->aniName,"S_WALKWL") || ani->aniType!=zMDL_ANI_TYPE_NORMAL
        || !model->IsAniActive(ani)) return false;
    for (const char* transition : {
        "T_WALK_2_WALKWL","T_WALKWL_2_WALK","T_WALKWR_2_WALK",
        "T_WALKL_2_WALKWL","T_WALKWL_2_WALKL",
        "T_RUNL_2_WALKWL","T_WALKWL_2_RUNL",
        "T_SNEAKL_2_WALKWL","T_WALKWL_2_SNEAKL",
        "T_SWIMF_2_WALKWL","T_WALKWL_2_SWIMF",
        "T_WALKWSTRAFEL","T_WALKWSTRAFER","T_WALKWTURNL","T_WALKWTURNR",
        "S_WALKWBL","S_WALKWBR"
    }) if (ActiveByName(model,transition)) return false;
    return true;
}
void __fastcall AdvanceAnis(zCModel*,void*);
auto AdvanceAnisHook=Union::CreateHook(SIGNATURE_OF(&zCModel::AdvanceAnis),&AdvanceAnis,Union::HookType::Hook_Detours);
void __fastcall AdvanceAnis(zCModel* model,void* edx) {
    struct TurnScope {
        zCModel* m; bool hero;
        explicit TurnScope(zCModel* p):m(p),hero(p&&player&&p==player->GetModel()) {if (hero) {SyncMagicFallSuccessor(m);BeginTurn(m);BeginFallPose(m);}}
        ~TurnScope(){if (hero) {EndFallPose(m);EndTurn(m);FinishNativeFallVariants(m);U2TraceFrame(m);WaterTraceFrame(m);}}
    } turnScope(model);
    if (model && player && model==player->GetModel()) {
        // C5 gets first priority. M2 is an independent native automatic
        // successor and is armed only immediately before AdvanceAnis.
        if (ClimbPresent(model)) {
            if (HighClimbBusy(model)) { BeforeClimbAdvance(model); AdvanceAnisHook(model,edx); AfterClimbAdvance(model); return; }
            AfterClimbAdvance(model);
        }
        if (MidPresent(model)) {
            if (BeforeMidAdvance(model)) { AdvanceAnisHook(model,edx); AfterMidAdvance(model); return; }
            AfterMidAdvance(model);
        }
        if (LowPresent(model)) {
            if (BeforeLowAdvance(model)) { AdvanceAnisHook(model,edx); AfterLowAdvance(model); return; }
            AfterLowAdvance(model);
        }
    }
    if (!model || !std::isfinite(model->timeScale)
        || model->timeScale<=0.f) { AdvanceAnisHook(model,edx); return; }
    const float multiplier=FastSurfaceSwim(model)?1.4f:FastWade(model)?1.65f:1.f;
    if (multiplier==1.f) { AdvanceAnisHook(model,edx); return; }
    // Model-local and scoped to the engine's animation update. No change
    // to other NPCs, saved state, scripted animation FPS or global timer.
    const float prior=model->timeScale;
    model->timeScale=prior*multiplier;
    AdvanceAnisHook(model,edx);
    model->timeScale=prior;
}

// Vault V1 discovery only. Do not start a fly clip or disable the
// character collider here: a ray corridor is not a swept collision volume.
// Query only from the game render boundary, never within native collision
// callbacks, and restore the shared world's public trace result.
struct VaultTrace {
    zCWorld* world=nullptr;
    oCNpc* hero=nullptr;
    std::uint32_t last=0,logged=0;
    bool seen=false,reported=false;
    G2NRSprint::u2diag::History motion;
    G2NRSprint::vault::Result result=G2NRSprint::vault::Result::NoWall;
};
VaultTrace vaultTrace;
void ObserveVault() {
    using namespace G2NRSprint::vault;
    if(!player||!ztimer||!zinput||!state.enabled||gaitR3||!MovementSafe()||
       !ForwardHeld()||player->GetWeaponMode()!=NPC_WEAPON_NONE||
       zinput->GetState(zLOGICKEY_DOWN)>.5f||
       zinput->GetState(zLOGICKEY_STRAFELEFT)>.5f||
       zinput->GetState(zLOGICKEY_STRAFERIGHT)>.5f) {vaultTrace=VaultTrace{};return;}
    auto* ai=player->GetAnictrl();auto* model=player->GetModel();auto* world=player->GetHomeWorld();
    if(!ai||!model||!world||ai->model!=model||ai->vob!=player||ai->waterLevel||
       ai->state!=zCAIPlayer::zMV_STATE_STAND||ai->aboveFloor< -10.f||ai->aboveFloor>10.f||
       !Compatible(model)||!ModelHasOwn(model)||ClimbBusy(model)||LandingActive(model)||
       WadeBusy(model)||WadeNativeBusy(model)||ConflictingRunOverlay(model)){
       vaultTrace=VaultTrace{};return;
    }
    const auto stage=U2Stage(model,false);
    if(!stage.active||stage.frames!=33||std::strcmp(stage.name,"run")!=0){vaultTrace=VaultTrace{};return;}
    if(vaultTrace.world!=world||vaultTrace.hero!=player){vaultTrace=VaultTrace{};vaultTrace.world=world;vaultTrace.hero=player;}
    const auto time=static_cast<std::uint32_t>(ztimer->totalTime);
    if(vaultTrace.seen&&time-vaultTrace.last<40)return;
    vaultTrace.last=time;vaultTrace.seen=true;
    const auto pos=player->GetPositionWorld(),at=player->GetAtVectorWorld();
    const auto motion=vaultTrace.motion.sample(time,pos[0],pos[2]);
    const double n=std::hypot(double(at[0]),double(at[2]));
    if(!motion.valid||!std::isfinite(n)||n<.9||std::fabs(at[1])>.10f)return;
    const float fx=float(at[0]/n),fz=float(at[2]/n);
    const double speed=motion.vx*fx+motion.vz*fz,lateral=motion.vx*fz-motion.vz*fx;
    if(speed<2.5||speed>6.0||std::fabs(lateral)>.65)return;
    const auto* obj=player->GetCollisionObject();
    if(!obj)return;const auto* cls=obj->GetCollObjClass();
    if(cls!=zCCollObjectCharacter::S_GetCollObjClass()&&cls!=&oCCollObjectCharacter::s_oCollObjClass)return;
    const auto* cc=static_cast<const zCCollObjectCharacter*>(obj);
    const auto& sp=cc->m_oSpatialState;
    if(sp.m_bIsUninited||!sp.m_poFloorPoly||sp.m_bFloorIsVob||sp.m_poWaterPoly||
       !std::isfinite(sp.m_fFloorY))return;
    const float fy=sp.m_fFloorY;
    if(!std::isfinite(pos[0])||!std::isfinite(pos[1])||!std::isfinite(pos[2])||std::fabs(pos[1]-fy)>250)return;
    struct RestoreReport {zCWorld* w;zTTraceRayReport prior;~RestoreReport(){w->traceRayReport=prior;}} restore{world,world->traceRayReport};
    auto toWorld=[&](Point p){return zVEC3(pos[0]+fz*p.x+fx*p.z,fy+p.y,pos[2]-fx*p.x+fz*p.z);};
    auto ray=[&](Point a,Point b)->Hit{
        const auto start=toWorld(a),end=toWorld(b);
        constexpr int flags=zTRACERAY_VOB_BBOX|zTRACERAY_STAT_POLY|zTRACERAY_POLY_NORMAL|
            zTRACERAY_POLY_2SIDED|zTRACERAY_POLY_TEST_WATER;
        if(!world->TraceRayNearestHit(start,end-start,static_cast<zCVob*>(player),flags))return {};
        const auto& r=world->traceRayReport;const auto& p=r.foundIntersection;const auto& q=r.foundPolyNormal;
        if(!r.foundHit||r.foundVob||!r.foundPoly||!r.foundPoly->material||
           r.foundPoly->material->matGroup==zMAT_GROUP_WATER)return {Kind::Other};
        return {Kind::Static,{(p[0]-pos[0])*fz-(p[2]-pos[2])*fx,p[1]-fy,(p[0]-pos[0])*fx+(p[2]-pos[2])*fz},
            {q[0]*fz-q[2]*fx,q[1],q[0]*fx+q[2]*fz}};
    };
    const auto s=inspect(ray);
    if(s.result==Result::NoWall){vaultTrace.reported=false;return;}
    if(vaultTrace.reported&&time-vaultTrace.logged<350)return;
    vaultTrace.reported=true;vaultTrace.logged=time;vaultTrace.result=s.result;
    char msg[300]{};
    std::snprintf(msg,sizeof(msg),"Vault V1 probe (read-only): result=%s front=%.1f height=%.1f rear=%.1f rays=%d phase=%.2f speed=%.2fm/s lateral=%.2fm/s world=%.1f,%.1f,%.1f",
       name(s.result),s.front,s.height,s.depth,s.rays,stage.phase,speed,lateral,pos[0],fy,pos[2]);
    Log(msg);
}

void __fastcall Render(oCGame*,void*);
auto RenderHook=Union::CreateHook(SIGNATURE_OF(&oCGame::Render),&Render,Union::HookType::Hook_Detours);
void __fastcall Render(oCGame* game,void* edx) {
    if (game==ogame) { Tick(); ObserveVault(); }
    RenderHook(game,edx);
}
void __fastcall Save(oCGame*,void*,int,zBOOL);
auto SaveHook=Union::CreateHook(SIGNATURE_OF(&oCGame::WriteSavegame),&Save,Union::HookType::Hook_Detours);
void __fastcall Save(oCGame* game,void* edx,int slot,zBOOL globals) {
    if (game!=ogame) { SaveHook(game,edx,slot,globals); return; }
    // Never strip live animation overlays to write a save. Doing so stops
    // animation channels while the controller still remembers their IDs,
    // a particularly bad moment if a brake/acceleration is in progress.
    struct SavingScope {
        bool prior;
        SavingScope():prior(state.saving) {U2StopTrace();WaterTraceReset();state.saving=true;}
        ~SavingScope() {state.saving=prior;}
    } guard;
    SaveHook(game,edx,slot,globals);
    Log("save completed; runtime overlays preserved");
}
// Verified in the G2A executable: oCNpc::Archive at 0x746470 writes
// activeOverlays.numInArray to "numOverlays" at 0x7466B7, then serializes
// each string in reverse order at 0x7466E0. The visual is held by a native
// reference and restored by the engine before it writes those fields.
// Store only native/third-party overlay names, without touching the model,
// animation channels, NPC body state, or the backing storage of the list.
void __fastcall ArchiveNpc(oCNpc*,void*,zCArchiver&);
auto NpcArchiveHook=Union::CreateHook(SIGNATURE_OF(&oCNpc::Archive),
    &ArchiveNpc,Union::HookType::Hook_Detours);
void __fastcall ArchiveNpc(oCNpc* npc,void* edx,zCArchiver& arc) {
    if (!npc || npc!=player || !arc.InSaveGame()) {
        NpcArchiveHook(npc,edx,arc); return;
    }
    int removed=0;
    {
        const auto omit=[](const zSTRING& name) {
            for (const auto* own:OwnedNames) if (PrototypeName(name,own)) return true;
            return false;
        };
        G2NRSprint::ScopedArchiveFilter filter(npc->activeOverlays,omit);
        removed=filter.removed();
        NpcArchiveHook(npc,edx,arc);
    }
    if (removed) {
        char msg[100];
        std::snprintf(msg,sizeof(msg),"save archive: omitted %d owned names; live model unchanged",removed);
        Log(msg);
    }
}
void __fastcall Load(oCGame*,void*,int,zBOOL);
auto LoadHook=Union::CreateHook(SIGNATURE_OF(&oCGame::LoadSavegame),&Load,Union::HookType::Hook_Detours);
void __fastcall Load(oCGame* game,void* edx,int slot,zBOOL globals) {
    if (game!=ogame) { LoadHook(game,edx,slot,globals); return; }
    Reset(); changingWorld=true; LoadHook(game,edx,slot,globals); changingWorld=false; Reset();
}
void __fastcall NewGame(oCGame*,void*,int,const zSTRING&);
auto NewHook=Union::CreateHook(SIGNATURE_OF(&oCGame::LoadGame),&NewGame,Union::HookType::Hook_Detours);
void __fastcall NewGame(oCGame* game,void* edx,int slot,const zSTRING& level) {
    if (game!=ogame) { NewHook(game,edx,slot,level); return; }
    Reset(); changingWorld=true; NewHook(game,edx,slot,level); changingWorld=false; Reset();
}
void __fastcall ChangeLevel(oCGame*,void*,const zSTRING&,const zSTRING&);
auto LevelHook=Union::CreateHook(SIGNATURE_OF(&oCGame::ChangeLevel),&ChangeLevel,Union::HookType::Hook_Detours);
void __fastcall ChangeLevel(oCGame* game,void* edx,const zSTRING& level,const zSTRING& start) {
    if (game!=ogame) { LevelHook(game,edx,level,start); return; }
    Reset(); changingWorld=true; LevelHook(game,edx,level,start); changingWorld=false; Reset();
}
void __fastcall Done(oCGame*,void*);
auto DoneHook=Union::CreateHook(SIGNATURE_OF(&oCGame::Done),&Done,Union::HookType::Hook_Detours);
void __fastcall Done(oCGame* game,void* edx) {
    if (game!=ogame) { DoneHook(game,edx); return; }
    Reset(); shuttingDown=true; DoneHook(game,edx); shuttingDown=false;
}
}
}
