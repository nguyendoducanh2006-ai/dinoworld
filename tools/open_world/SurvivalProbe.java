package survivalcheck;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.Care;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.*;
import net.minecraft.server.level.*;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.*;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import java.io.File;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Mob;
@Mod("survivalprobe")
@EventBusSubscriber(modid="survivalprobe")
public class SurvivalProbe {
 static volatile boolean started;
 static volatile int phase;
 static int age,frames;
 static final String runId="survey_"+System.currentTimeMillis();
 static void check(boolean ok,String s){if(!ok)throw new IllegalStateException(s);}
 static void log(String s){System.out.println("FIELD "+s);}

 static int scene, exitDelay;
 static volatile int t;
 static ServerLevel w;
 static volatile int zone=-1;
 static int cx,cz;
 static final String[] dimensions={"dinosaur_era","ice_age_era"};
 static final String[] biomes={"cycad_lowlands","mammoth_steppe"};
 static java.io.PrintWriter csv;
 static long start;
 static volatile long last;
 static void sampleStalls(){
   Thread server=Thread.currentThread();
   Thread sampler=new Thread(()->{
     for(int i=0;i<360 && phase>=0;i++){
       try{Thread.sleep(100);}catch(InterruptedException stop){return;}
       if(last==0 || System.nanoTime()-last<150000000L)continue;
       var trace=new StringBuilder();
       for(var f:server.getStackTrace()){
         var name=f.getClassName();
         if(name.startsWith("com.dinoworldteam.") || (trace.length()<560 && name.startsWith("net.minecraft.")))
           trace.append(name.substring(name.lastIndexOf('.')+1)).append('.').append(f.getMethodName()).append('@').append(f.getLineNumber()).append(" ");
       }
       log("STACK "+(System.nanoTime()-last)/1000000+" "+trace);
     }
   },"Field server sampler");
   sampler.setDaemon(true);
   sampler.start();
 }
 static final boolean verifyReload=Boolean.getBoolean("dinoworld.verifyReload");
 static volatile BlockPos marker;
 static volatile long closing;
 static volatile boolean clockFlushed;
 static volatile net.minecraft.network.Connection localPeer;
 // Test-only: queue a vanilla clock update behind a busy local writer on exit.
 static void exerciseClose(Minecraft mc) {
   clockFlushed=false;
   var peer=localPeer;
   check(peer!=null && peer.isMemoryConnection() && peer.isConnected(),"Missing local server peer");
   var clock=new net.minecraft.network.protocol.game.ClientboundSetTimePacket(
       mc.level.getGameTime(), mc.level.getDayTime(),true);
   peer.channel().eventLoop().execute(()->java.util.concurrent.locks.LockSupport.parkNanos(30000000L));
   peer.send(clock,new net.minecraft.network.PacketSendListener(){
     @Override public void onSuccess(){clockFlushed=true;log("CLOSE clock=flushed");}
     @Override public net.minecraft.network.protocol.Packet<?> onFailure(){log("CLOSE clock=failed");return null;}
   });
 }
 static final boolean iceGate=Boolean.getBoolean("dinoworld.iceGate");
 static final int keyLead=Integer.getInteger("dinoworld.keyLead",0);
 static BlockPos machine,gate;
 static long contact,arrived,peak,readyAt;
 static int afterArrival;
 static void portal(ServerPlayer p){
   long now=System.nanoTime();
   var level=p.serverLevel();
   if(age==65){
     start=last=now;
     sampleStalls();
     p.setGameMode(GameType.CREATIVE);
     p.getAbilities().flying=true;
     p.onUpdateAbilities();
     machine=p.blockPosition().above(12);
     level.setBlockAndUpdate(machine,BuiltInRegistries.BLOCK.get(DinoWorld.id("time_machine")).defaultBlockState());
     var lab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)level.getBlockEntity(machine);
     lab.setItem(0,BuiltInRegistries.ITEM.get(DinoWorld.id(iceGate?"ice_age_portal_key":"mesozoic_portal_key")).getDefaultInstance());
     log("GATE keyInserted leadTicks="+keyLead);
   }
   if(age==65+keyLead){
     start=now;
     var lab=(com.dinoworldteam.dinoworld.gameplay.LabStorage)level.getBlockEntity(machine);
     check(lab.ignitePortal(level),"Gate activation failed");
     gate=machine.west(2).above();
     check(level.getBlockState(gate).is(BuiltInRegistries.BLOCK.get(DinoWorld.id(iceGate?"ice_age_gate":"mesozoic_gate"))),"Gate missing");
     log("GATE activated at="+gate+" ice="+iceGate);
   }
   peak=Math.max(peak,now-last);
   last=now;
   if(iceGate && seed==917324L && readyAt==0 && age>65+keyLead) {
     // The previously surveyed arrival at (-184, 200). Poll only loaded chunks.
     var era=p.server.getLevel(net.minecraft.resources.ResourceKey.create(
        net.minecraft.core.registries.Registries.DIMENSION,DinoWorld.id("ice_age_era")));
     int full=0;
     for(int x=-13;x<=-11;x++)for(int z=11;z<=13;z++)
       if(era.getChunkSource().getChunkNow(x,z)!=null)full++;
     if(full==9){readyAt=now;log("GATE terrainReadyMs="+(now-start)/1000000);}
   }
   if(age==105+keyLead){
     if(iceGate && seed==917324L && readyAt>0) {
       var ice=p.server.getLevel(net.minecraft.resources.ResourceKey.create(
           net.minecraft.core.registries.Registries.DIMENSION,DinoWorld.id("ice_age_era")));
       var pos=new BlockPos(-182,69,200);
       log("GATE readyBeforeContact="+(ice.isLoaded(pos) && ice.getBlockState(pos).is(
           BuiltInRegistries.BLOCK.get(DinoWorld.id("ice_age_gate")))));
     }
     contact=now;
     p.teleportTo(gate.getX()+.5,gate.getY()+.05,gate.getZ()+.5);
   }
   if(level.dimension().location().equals(DinoWorld.id(iceGate?"ice_age_era":"dinosaur_era"))){
     if(arrived==0){
       arrived=now;
       var returnBlock=BuiltInRegistries.BLOCK.get(DinoWorld.id(iceGate?"ice_age_gate":"mesozoic_gate"));
       boolean gatePresent=level.getBlockState(p.blockPosition().east(2).above()).is(returnBlock);
       boolean floor=!level.getBlockState(p.blockPosition().below()).isAir();
       log("GATE return="+gatePresent+" floor="+floor);
       log("GATE support="+p.mainSupportingBlockPos+" nearArrival="+p.mainSupportingBlockPos.map(
           block->block.closerThan(p.blockPosition(),3)).orElse(true));
       log("GATE arrival="+p.blockPosition()+" contactMs="+(now-contact)/1000000+" activationMs="+(now-start)/1000000);
     }
     if(++afterArrival==100){
       log("GATE peakTickGapMs="+peak/1000000);
       phase=-1;
     }
   }
   if(age>750){log("GATE FAILED timeout");phase=-1;}
 }
 static final long seed=Long.getLong("dinoworld.surveySeed",917323L);
 static final int end=Integer.getInteger("dinoworld.surveyTicks",48000);
 static boolean ours(net.minecraft.world.entity.Entity e){return e instanceof Dinosaur || e instanceof net.minecraft.world.entity.animal.Animal || e instanceof net.minecraft.world.entity.animal.AbstractFish;}
 static void emit(String event, net.minecraft.world.entity.Entity e,String extra){
   if(csv==null||w==null||e.level()!=w||!ours(e))return;
   String kind=e instanceof Dinosaur d ? (d.species().predator()?"P":"H"):"V";
   String diet=e instanceof Dinosaur d?d.species().diet():"-";
   String species=BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString();
   int h=e instanceof Dinosaur d?d.hunger():-1;
   int water=e instanceof Dinosaur d?Care.stat(d,"Thirst"):-1;
   long rest=e.getPersistentData().getLong("dwBreedCooldown");
   var mob=(Mob)e;
   csv.println(zone+","+t+","+event+","+e.getId()+","+e.getUUID()+","+species+","+kind+","+diet+","+e.tickCount+","+(e.getBlockX()-cx)+","+e.getBlockY()+","+(e.getBlockZ()-cz)+","+h+","+water+","+mob.getHealth()+","+rest+","+(mob.getTarget()==null?"-":mob.getTarget().getId())+","+extra);
 }
 @SubscribeEvent public static void join(net.neoforged.neoforge.event.entity.EntityJoinLevelEvent event){
   if(event.getLevel()==w && event.getEntity() instanceof Mob m)
    emit(event.loadedFromDisk()?"reload":"join",m,""+m.getSpawnType());
 }
 @SubscribeEvent public static void leave(net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent event){
   if(event.getLevel()==w)emit("leave",event.getEntity(),""+event.getEntity().getRemovalReason());
 }
 @SubscribeEvent public static void die(net.neoforged.neoforge.event.entity.living.LivingDeathEvent event){
   var killer=event.getSource().getEntity();
   emit("death",event.getEntity(),event.getSource().getMsgId()+"|"+(killer==null?"-":BuiltInRegistries.ENTITY_TYPE.getKey(killer.getType())));
 }
 static BlockPos pending;
 static long locateMs,requestTime,waitPeak,arrivalPeak;
 static int polls;
 static void travel(ServerPlayer p)throws Exception{
   if(csv==null){
    csv=new java.io.PrintWriter(new File(p.server.getServerDirectory().toFile(),runId+".csv"));
    csv.println("world,t,event,id,uuid,species,kind,diet,age,x,y,z,hunger,water,hp,rest,target,extra");
   }
   zone++; t=0;
   w=p.server.getLevel(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.DIMENSION,DinoWorld.id(dimensions[zone])));
   w.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(true,p.server);
   var biome=net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.BIOME,DinoWorld.id(biomes[zone]));
   long t0=System.nanoTime();
   var near=w.findClosestBiome3d(b -> b.is(biome),new BlockPos(8,70,8),1200,48,64);
   var center=near==null?new BlockPos(8,70,8):near.getFirst();
   var src=w.getChunkSource();
   var gen=src.getGenerator().getBiomeSource();
   var sampler=src.randomState().sampler();
   var seedPos=center;
   int best=-1;
   for(int i=-6;i<=6;i++)for(int j=-6;j<=6;j++){
     int x=seedPos.getX()+i*64,z=seedPos.getZ()+j*64;
     int score=-Math.abs(i)-Math.abs(j);
     for(int a=-2;a<=2;a++)for(int b=-2;b<=2;b++)
       if(gen.getNoiseBiome((x+a*40)>>2,17,(z+b*40)>>2,sampler).is(biome))score+=20;
     if(score>best){best=score;center=new BlockPos(x,70,z);}
   }
   log("BIOME score="+best);
   cx=center.getX();cz=center.getZ();
   pending=center;
   requestTime=System.nanoTime();
   locateMs=(requestTime-t0)/1000000;
   last=t0;
   polls=0;
   waitPeak=arrivalPeak=0;
   src.addRegionTicket(TicketType.PORTAL,new ChunkPos(center),0,center);
 }
 static void poll(ServerPlayer p) {
   long now=System.nanoTime();
   waitPeak=Math.max(waitPeak,now-last);
   last=now;
   if(++polls>500){log("FAILED warmup timeout");csv.close();phase=-1;return;}
   if(w.getChunkSource().getChunkNow(cx>>4,cz>>4)==null)return;
   w.getChunkSource().removeRegionTicket(TicketType.PORTAL,new ChunkPos(pending),0,pending);
   pending=null;
   int y=w.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,cx,cz);
   check(y>0,"Missing surface");
   p.setGameMode(GameType.CREATIVE);
   p.getAbilities().flying=true;p.onUpdateAbilities();
   p.teleportTo(w,cx+.5,y+10,cz+.5,0,34);
   p.setOnGround(false);
   p.getAbilities().flying=true;p.onUpdateAbilities();
   start=System.nanoTime();
   log("LOAD zone="+zone+" locateMs="+locateMs+" asyncWaitMs="+(now-requestTime)/1000000
       +" peakGapMs="+waitPeak/1000000+" transferMs="+(start-now)/1000000);
   log("ENTER "+runId+" zone="+zone+" pos="+cx+","+y+","+cz+" biome="+w.getBiome(new BlockPos(cx,y,cz)).unwrapKey()+" spawn="+w.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)+" mode="+p.gameMode.getGameModeForPlayer());
 }
 @SubscribeEvent public static void server(ServerTickEvent.Post e)throws Exception{
   if(!started||e.getServer().getPlayerList().getPlayers().isEmpty()||phase<0)return;
   var p=e.getServer().getPlayerList().getPlayers().getFirst();
   localPeer=p.connection.getConnection();
   if(++age<65)return;
   if(scene==1) {
     if(age==120){
       boolean ice=p.level().dimension().location().equals(DinoWorld.id("ice_age_era"));
       boolean restored=ice && p.level().getBlockState(marker).is(net.minecraft.world.level.block.Blocks.LODESTONE);
       log("RELOAD ice="+ice+" marker="+restored+" pos="+marker);
       phase=-1;
     }
     return;
   }
   if(Boolean.getBoolean("dinoworld.surveyPortal")){portal(p);return;}
   if(age==65){travel(p);return;}
   if(pending!=null){poll(p);return;}
   long now=System.nanoTime();
   if(t<100 && last!=0){
     long interval=now-last;
     arrivalPeak=Math.max(arrivalPeak,interval);
     if(interval>250000000L)log("GAP tick="+t+" ms="+interval/1000000);
     if(t==99)log("ARRIVAL zone="+zone+" first100PeakMs="+arrivalPeak/1000000);
   }
   last=now;
   t++;
   if(t==160 && end>160) {
     boolean alreadySprinting=e.getServer().tickRateManager().requestGameToSprint(end-160);
     log("SPRINT zone="+zone+" ticks="+(end-160)+" previouslySprinting="+alreadySprinting);
   }
   if(t%200==0 || t==100){
     int pred=0,herb=0,v=0,nearby=0;
     for(var a:w.getAllEntities()){
       if(!ours(a)||!a.isAlive())continue;
       long dx=a.getBlockX()-cx,dz=a.getBlockZ()-cz;
       if(dx*dx+dz*dz>96*96)continue;
       if(a instanceof Dinosaur d){if(d.species().predator())pred++;else herb++;}
       else v++;
       if(dx*dx+dz*dz<1024)nearby++;
       emit("sample",a,"-");
     }
     csv.println(zone+","+t+",count,-,-,-,-,-,-,-,-,-,-,-,-,-,-,"+pred+"|"+herb+"|"+v+"|"+nearby);csv.flush();
     if(t%2400==0 || t<=600)log("CENSUS z="+zone+" t="+t+" predators="+pred+" grazers="+herb+" vanilla="+v+" near="+nearby+" s="+(System.nanoTime()-start)/1000000000);
   }
   if(t==end){
     log("END zone="+zone+" player="+p.blockPosition()+" tick="+w.getGameTime());
     if(zone==1 && verifyReload){
       marker=p.blockPosition().above(4);
       w.setBlockAndUpdate(marker,net.minecraft.world.level.block.Blocks.LODESTONE.defaultBlockState());
       log("SAVE marker="+marker);
     }
     w=null;
     if(zone==1){csv.close();csv=null;phase=-1;return;}
     travel(p);
   }
 }
 static boolean renderChecked;
 @SubscribeEvent public static void tick(ClientTickEvent.Post e)throws Exception{
  var mc=Minecraft.getInstance();
  if(Boolean.getBoolean("dinoworld.checkRenderers") && !renderChecked && mc.level!=null && mc.player!=null) {
   RenderChecks.verify(mc);
   renderChecked=true;
  }
  if(!started&&mc.screen instanceof TitleScreen && mc.getOverlay()==null){
   started=true;
   String folder=runId+"_"+scene;
   age=exitDelay=0;
   phase=0;
   mc.getWindow().setWindowed(1280,720);
   mc.options.renderDistance().set(6);
   mc.options.simulationDistance().set(5);
   mc.options.framerateLimit().set(60);
   mc.options.setCameraType(CameraType.FIRST_PERSON);mc.options.hideGui=false;mc.options.fov().set(82);mc.options.pauseOnLostFocus=false;var entry=net.neoforged.fml.ModList.get().getModContainerById("dinoworld").orElseThrow().getModInfo();
   var path=entry.getOwningFile().getFile().getFilePath();
   check(java.nio.file.Files.isSameFile(path,new File(mc.gameDirectory,"mods/"+entry.getVersion()+".jar").toPath()),"Wrong mod");
   var flows=mc.createWorldOpenFlows();

   log("seed="+seed+" version="+entry.getVersion()+" source="+path);
   if(scene==1){
     flows.openWorld(runId+"_0",()->log("RELOAD cancelled"));
     return;
   }
   flows.createFreshLevel(folder,new LevelSettings(folder,GameType.SURVIVAL,false,Difficulty.NORMAL,true,
      new GameRules(),WorldDataConfiguration.DEFAULT),new WorldOptions(seed,true,false),
      WorldPresets::createNormalWorldDimensions,mc.screen);
   return;
  }
  if(phase<0){
   mc.options.keyUp.setDown(false);
   mc.options.keyLeft.setDown(false);
   mc.options.keyUse.setDown(false);
   if(++exitDelay<40)return;
   if(mc.level!=null){
     closing=System.nanoTime();
     log("saving trial "+scene);
     if(Boolean.getBoolean("dinoworld.testClose"))exerciseClose(mc);
     mc.level.disconnect();
     mc.disconnect(new net.minecraft.client.gui.screens.GenericMessageScreen(net.minecraft.network.chat.Component.translatable("menu.savingLevel")));
     mc.setScreen(new TitleScreen());
     exitDelay=0;
     return;
   }
   if(mc.getSingleplayerServer()!=null || mc.getConnection()!=null || !(mc.screen instanceof TitleScreen))return;
   if(Boolean.getBoolean("dinoworld.testClose"))check(clockFlushed,"Last packet was lost");
   if(Boolean.getBoolean("dinoworld.checkRenderers"))check(renderChecked,"Renderer check skipped");
   log("disconnected trial "+scene+" saveMs="+(System.nanoTime()-closing)/1000000);
   if(++scene>=(verifyReload && marker!=null ? 2 : 1))mc.stop();
   else started=false;
   return;
  }
  if(mc.player==null||mc.level==null||mc.getOverlay()!=null)return;

 if(mc.screen==null && zone>=0 && t>100 && t<160 && frames!=zone+1){frames=zone+1;shot(mc,"open"+zone);}
 }
 static void shot(Minecraft mc,String n)throws Exception{
   try(var img=Screenshot.takeScreenshot(mc.getMainRenderTarget())){
    new File(mc.gameDirectory,"screenshots").mkdirs();
    img.writeToFile(new File(mc.gameDirectory,"screenshots/"+runId+"_"+n+".png"));
   }
 }
}
