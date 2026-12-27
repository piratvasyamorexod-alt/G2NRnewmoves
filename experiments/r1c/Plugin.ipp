#pragma once
#include "save_filter.hpp"
#include <array>
#include <climits>
#include <cstring>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <filesystem>
#include <string_view>

namespace GOTHIC_NAMESPACE {
namespace {
constexpr char Proto[]="G2NR_R1CTST";
constexpr char Overlay[]="G2NR_R1CTST.MDS";
constexpr unsigned long Checksum=0xc63488c2UL;
struct Clip {const char* name;int frames;};
constexpr Clip Clips[]={
    {"S_RUNL",33},{"S_MAGRUNL",33},
    {"T_RUN_2_RUNL",17},{"T_MAGRUN_2_MAGRUNL",17},
    {"T_RUNL_2_RUN",26},{"T_RUNR_2_RUN",26},
    {"T_MAGRUNL_2_MAGRUN",26},{"T_MAGRUNR_2_MAGRUN",26}
};
bool wanted=false,latched=false,saving=false,changing=false,rejected=false;
ULONGLONG lastToggle=0;
const char* lastWait=nullptr;
int lastRunState=-1;
oCNpc* knownHero=nullptr;
zCWorld* knownWorld=nullptr;
zCModelPrototype* pinnedRoot=nullptr;
zCModelPrototype* pinnedTest=nullptr;

void Log(const char* line) {
    wchar_t exe[4096]{};
    const DWORD n=GetModuleFileNameW(nullptr,exe,4096);
    std::ofstream file;
    if(n>0&&n<4096) file.open(std::filesystem::path(exe).parent_path()/L"R1C.log",std::ios::app);
    if(!file){file.clear();file.open("R1C.log",std::ios::app);}
    if(file)file<<"[R1C test 1.1] "<<line<<'\n';
}
bool Eq(const zSTRING& a,const char* b){return _stricmp(a.ToChar(),b)==0;}
bool SameProto(const zSTRING& a,const char* wantedName){
    std::string_view s(a.ToChar());
    auto slash=s.find_last_of("\\/");
    if(slash!=std::string_view::npos)s.remove_prefix(slash+1);
    auto dot=s.find_last_of('.');
    if(dot!=std::string_view::npos)s=s.substr(0,dot);
    return s.size()==std::strlen(wantedName)&&_strnicmp(s.data(),wantedName,s.size())==0;
}
bool Own(const zCModelPrototype* p){return p&&(SameProto(p->modelProtoName,Proto)||SameProto(p->modelProtoFileName,Proto));}
zCModelPrototype* Find(zCModel* m){
    if(m)for(int i=1;i<m->modelProtoList.GetNumInList();++i)if(Own(m->modelProtoList[i]))return m->modelProtoList[i];
    return nullptr;
}
bool Listed(){
    if(player)for(int i=0;i<player->activeOverlays.GetNumInList();++i)if(SameProto(player->activeOverlays[i],Proto))return true;
    return false;
}
zCModelAni* Ani(zCModelPrototype* p,const char* n){
    if(p)for(int j=0;j<p->protoAnis.GetNumInList();++j){auto* a=p->protoAnis[j];if(a&&Eq(a->aniName,n))return a;}
    return nullptr;
}
bool RootOK(zCModel* m){
    if(!m||m->modelProtoList.GetNumInList()<1)return false;
    auto* p=m->modelProtoList[0];
    return p&&p->nodeListChecksum==Checksum&&p->nodeList.GetNumInList()==34&&!p->baseModelProto&&(!pinnedRoot||p==pinnedRoot);
}
bool Conflict(zCModel* m){
    if(!m)return true;
    for(int i=1;i<m->modelProtoList.GetNumInList();++i){
        auto* p=m->modelProtoList[i];if(!p||Own(p))continue;
        if(SameProto(p->modelProtoName,"HUMANS_SPRINT")||SameProto(p->modelProtoFileName,"HUMANS_SPRINT"))return true;
        for(auto& c:Clips)if(Ani(p,c.name))return true;
    }
    return false;
}
bool ExistingIDs(zCModel* m){
    for(auto& c:Clips)if(m->GetAniIDFromAniName(zSTRING(c.name))<0)return false;
    return true;
}
bool PinRoot(zCModel* m){
    if(!RootOK(m))return false;
    auto* root=m->modelProtoList[0];
    if(!pinnedRoot){
        if(root->refCtr<=0||root->refCtr==INT_MAX)return false;
        ++root->refCtr;pinnedRoot=root;
    }
    return true;
}
bool PinTest(zCModel* m){
    auto* p=Find(m);
    if(!p||!PinRoot(m)||p->baseModelProto!=pinnedRoot||p->refCtr<=0||p->refCtr==INT_MAX||(pinnedTest&&pinnedTest!=p))return false;
    if(!pinnedTest){++p->refCtr;pinnedTest=p;}
    return true;
}
bool Selected(zCModel* m){
    auto* p=Find(m);
    if(!p)return false;
    for(auto& c:Clips){
        auto* a=Ani(p,c.name);
        if(!a||a->numFrames!=c.frames||std::fabs(a->fpsRate-50.f)>.01f||a->aniType!=zMDL_ANI_TYPE_NORMAL
           ||m->GetAniFromAniID(a->aniID)!=a)return false;
    }
    return true;
}
bool Remove(){
    if(!player||!player->GetHomeWorld())return false;
    auto* m=player->GetModel();
    if(!Find(m)&&!Listed())return true;
    if(!RootOK(m)|| (Find(m)&&!PinTest(m))){rejected=true;Log("unsafe identity; no removal attempted");return false;}
    player->RemoveOverlay(zSTRING(Overlay));
    const bool ok=!Find(player->GetModel())&&!Listed();
    if(!ok)rejected=true;
    Log(ok?"G: R1C detached":"detach failed; disabled");
    return ok;
}
bool Context(){
    if(changing||saving||!ogame||!player||!player->GetHomeWorld()||player->GetHomeWorld()!=ogame->GetWorld()
        ||ogame->inLoadSaveGame||ogame->loadNextLevel||ogame->IsOnPause()||!ogame->GetShowPlayerStatus()||zCMenu::GetActive()
        ||!hWndApp||!GetForegroundWindow()||GetAncestor(GetForegroundWindow(),GA_ROOT)!=GetAncestor(hWndApp,GA_ROOT)
        ||player->IsDead()||player->IsUnconscious()||player->inventory2.IsOpen()||player->IsInGlobalCutscene()
        ||!oCInformationManager::GetInformationManager().HasFinished())return false;
    for(auto* n=oCItemContainer::contList.GetNextInList();n;n=n->GetNextInList()){
        auto* c=n->GetData();if(c&&c->IsOpen())return false;
    }
    return true;
}
const char* GroundBlock(zCModel* m,bool attaching){
    if(!m||!Context())return "context";
    if(player->GetInteractMob()||player->interactItem)return "interaction";
    auto* ai=player->GetAnictrl();
    if(!ai)return "controller";
    const int bs=player->GetBodyState(),body=bs&BS_ONLY_STATE;
    if(bs&BS_MOD_ACTIVE)return "active state";
    if(body!=BS_STAND&&body!=BS_RUN&&body!=BS_SPRINT)return "body state";
    if(ai->waterLevel!=0||ai->GetActionMode()>=ANI_ACTION_WATERWALK)return "water";
    if(ai->aboveFloor>50.0f)return "airborne";
    if(attaching&&ai->walkmode!=ANI_WALKMODE_RUN)return "walk mode";
    if(!attaching)for(int j=4;j<8;++j){
        auto* a=Ani(Find(m),Clips[j].name);
        if(a&&m->IsAniActive(a))return "braking";
    }
    return nullptr;
}
void WaitLog(const char* reason){
    if(reason==lastWait)return;
    lastWait=reason;
    if(!reason)return;
    auto* ai=player?player->GetAnictrl():nullptr;
    char line[180]{};
    std::snprintf(line,sizeof(line),"G: waiting %s, body=%d mode=%d action=%d water=%d floor=%.1f",reason,
       player?player->GetBodyState():-1,ai?int(ai->walkmode):-1,ai?int(ai->GetActionMode()):-1,
       ai?int(ai->waterLevel):-1,ai?double(ai->aboveFloor):-1.0);
    Log(line);
}
void TraceRunning(zCModel* m){
    auto* p=Find(m);
    if(!p)return;
    int mask=0;
    for(int j=0;j<8;++j){
        auto* a=Ani(p,Clips[j].name);
        if(a&&m->IsAniActive(a))mask|=1<<j;
    }
    if(mask==lastRunState)return;
    lastRunState=mask;
    char line[180]{};
    std::snprintf(line,sizeof(line),"R1C active clips mask=0x%02X run=%d magic=%d",mask,(mask&1)!=0,(mask&2)!=0);
    Log(line);
}
bool TestMode(){
    const int weapon=player->GetWeaponMode();
    return weapon==NPC_WEAPON_MAG||(weapon==NPC_WEAPON_NONE&&!player->GetLeftHand()&&!player->GetRightHand());
}
void Reset(){
    wanted=false;latched=false;lastWait=nullptr;lastRunState=-1;
    if(player&&player->GetHomeWorld()&&(Listed()||Find(player->GetModel())))Remove();
    knownHero=nullptr;knownWorld=nullptr;
}
bool PlainKey(){return !((GetAsyncKeyState(VK_MENU)|GetAsyncKeyState(VK_SHIFT)|GetAsyncKeyState(VK_CONTROL))&0x8000);}
void RequestToggle(){
    if(latched)return;
    latched=true;
    const auto now=GetTickCount64();
    if(lastToggle&&now-lastToggle<140)return;
    lastToggle=now;
    if(knownHero!=player||knownWorld!=player->GetHomeWorld()){
        knownHero=player;knownWorld=player->GetHomeWorld();wanted=false;
    }
    if(!wanted&&(!RootOK(player->GetModel())||Conflict(player->GetModel())||rejected)){
        Log("G: refused; first disable Y/potion");return;
    }
    wanted=!wanted;lastWait=nullptr;lastRunState=-1;
    Log(wanted?"G: requested R1C":"G: requested normal gait");
}
void Tick(){
    const bool down=(GetAsyncKeyState('G')&0x8000)!=0||(zinput&&zinput->KeyPressed(KEY_G));
    if(!down)latched=false;
    if(changing||saving||!player||!player->GetHomeWorld()||!ogame)return;
    if(knownHero!=player||knownWorld!=player->GetHomeWorld()){
        knownHero=player;knownWorld=player->GetHomeWorld();wanted=false;lastWait=nullptr;lastRunState=-1;
    }
    if(!Context()){if(down)latched=true;return;}
    if(down&&!latched&&PlainKey())RequestToggle();
    auto* m=player->GetModel();
    if(!RootOK(m)){if(wanted)WaitLog("unsupported model");return;}
    const bool present=Find(m)||Listed();
    if(present&&(Conflict(m)||!TestMode()))wanted=false;
    if(present&&!wanted){
        if(auto* why=GroundBlock(m,false)){WaitLog(why);return;}
        WaitLog(nullptr);Remove();return;
    }
    if(present&&wanted){TraceRunning(m);return;}
    if(!wanted||rejected)return;
    if(auto* why=GroundBlock(m,true)){WaitLog(why);return;}
    WaitLog(nullptr);
    if(!TestMode()||Conflict(m)||!ExistingIDs(m)){
        wanted=false;Log("G: not applied (main sprint, potion, weapon or unsupported graph)");return;
    }
    if(!PinRoot(m)){wanted=false;rejected=true;return;}
    player->ApplyOverlay(zSTRING(Overlay));
    m=player->GetModel();
    if(!Find(m)||!Listed()||!PinTest(m)||!Selected(m)){
        wanted=false;rejected=true;
        Log("G: overlay validation failed");
        if(Find(m)&&pinnedTest==Find(m))Remove();
        return;
    }
    Log("G: R1C attached, eight existing animations verified");
    lastRunState=-1;
}
int __fastcall OnKey(oCGame*,void*,int);
auto KeyHook=Union::CreateHook(SIGNATURE_OF(&oCGame::HandleEvent),&OnKey,Union::HookType::Hook_Detours);
int __fastcall OnKey(oCGame* game,void* e,int key){
    if(game==ogame&&Context()&&PlainKey()){
        if(key==KEY_Y){wanted=false;return KeyHook(game,e,key);}
        if(key==KEY_G){RequestToggle();return TRUE;}
    }
    return KeyHook(game,e,key);
}
void __fastcall Render(oCGame*,void*);
auto RenderHook=Union::CreateHook(SIGNATURE_OF(&oCGame::Render),&Render,Union::HookType::Hook_Detours);
void __fastcall Render(oCGame* g,void* e){if(g==ogame)Tick();RenderHook(g,e);}
void __fastcall Archive(oCNpc*,void*,zCArchiver&);
auto ArchiveHook=Union::CreateHook(SIGNATURE_OF(&oCNpc::Archive),&Archive,Union::HookType::Hook_Detours);
void __fastcall Archive(oCNpc* n,void* e,zCArchiver& a){
    if(!n||n!=player||!a.InSaveGame()){ArchiveHook(n,e,a);return;}
    auto omit=[](const zSTRING& name){return SameProto(name,Proto);};
    G2NRSprint::ScopedArchiveFilter filter(n->activeOverlays,omit);
    ArchiveHook(n,e,a);
}
void __fastcall Save(oCGame*,void*,int,zBOOL);
auto SaveHook=Union::CreateHook(SIGNATURE_OF(&oCGame::WriteSavegame),&Save,Union::HookType::Hook_Detours);
void __fastcall Save(oCGame* g,void* e,int slot,zBOOL globals){
    if(g!=ogame){SaveHook(g,e,slot,globals);return;}
    const bool prior=saving;saving=true;SaveHook(g,e,slot,globals);saving=prior;
}
void __fastcall Load(oCGame*,void*,int,zBOOL);
auto LoadHook=Union::CreateHook(SIGNATURE_OF(&oCGame::LoadSavegame),&Load,Union::HookType::Hook_Detours);
void __fastcall Load(oCGame* g,void* e,int slot,zBOOL globals){
    if(g!=ogame){LoadHook(g,e,slot,globals);return;}
    Reset();changing=true;LoadHook(g,e,slot,globals);changing=false;Reset();
}
void __fastcall New(oCGame*,void*,int,const zSTRING&);
auto NewHook=Union::CreateHook(SIGNATURE_OF(&oCGame::LoadGame),&New,Union::HookType::Hook_Detours);
void __fastcall New(oCGame* g,void* e,int slot,const zSTRING& path){
    if(g!=ogame){NewHook(g,e,slot,path);return;}
    Reset();changing=true;NewHook(g,e,slot,path);changing=false;Reset();
}
void __fastcall Level(oCGame*,void*,const zSTRING&,const zSTRING&);
auto LevelHook=Union::CreateHook(SIGNATURE_OF(&oCGame::ChangeLevel),&Level,Union::HookType::Hook_Detours);
void __fastcall Level(oCGame* g,void* e,const zSTRING& path,const zSTRING& start){
    if(g!=ogame){LevelHook(g,e,path,start);return;}
    Reset();changing=true;LevelHook(g,e,path,start);changing=false;Reset();
}
void __fastcall Done(oCGame*,void*);
auto DoneHook=Union::CreateHook(SIGNATURE_OF(&oCGame::Done),&Done,Union::HookType::Hook_Detours);
void __fastcall Done(oCGame* g,void* e){if(g!=ogame){DoneHook(g,e);return;}Reset();changing=true;DoneHook(g,e);changing=false;}
}
}
