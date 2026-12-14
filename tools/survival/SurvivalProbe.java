package survivalcheck;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.*;
import net.minecraft.server.level.*;
import net.minecraft.world.Difficulty;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.*;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.*;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import java.io.File;

import net.minecraft.world.level.block.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Items;
import net.minecraft.world.entity.ai.attributes.Attributes;
@Mod("survivalprobe")
@EventBusSubscriber(modid="survivalprobe")
public class SurvivalProbe {
 static volatile boolean started;
 static volatile int phase;
 static int age,frames,elapsed;
 static final BlockPos base=new BlockPos(107,-49,64);
 static final String runId="arena107_"+System.currentTimeMillis();
 static void check(boolean ok,String s){if(!ok)throw new IllegalStateException(s);}
 static void log(String s){System.out.println("RUN107 "+s);}

 static int scene, exitDelay;static ServerLevel w;
 static EraBoss rex;
 static int cx,cy,cz,t,prev,rem,hit;
 static float hp;
 static boolean rage;
 static volatile String snap;
 static int field(Object o,String k)throws Exception{return (int)read(o,k);}
 static Object read(Object o,String k)throws Exception{var f=o.getClass().getDeclaredField(k);f.setAccessible(true);return f.get(o);}
 static void report(String s){log(scene+" t="+t+" "+s);}
 static void arena(ServerPlayer p){
 cx=p.getBlockX();cy=p.getBlockY();cz=p.getBlockZ();
 w.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,w.getServer());
 w.getGameRules().getRule(GameRules.RULE_SPAWN_RADIUS).set(0,w.getServer());
 w.setDefaultSpawnPos(p.blockPosition(),0);
 for(int x=-19;x<=19;x++)for(int z=-19;z<=19;z++){
 var base=new BlockPos(cx+x,cy,cz+z);
 w.setBlock(base.below(),Blocks.STONE_BRICKS.defaultBlockState(),18);
 boolean wall=Math.max(Math.abs(x),Math.abs(z))==19;
 for(int y=0;y<=12;y++)w.setBlock(base.above(y),(wall&&y<5?Blocks.DEEPSLATE_BRICKS:Blocks.AIR).defaultBlockState(),18);
 }
 }
 static void equip(ServerPlayer p,EquipmentSlot slot,net.minecraft.world.item.Item i){
 ItemStack stack=new ItemStack(i);
 if(scene>=2&&slot!=EquipmentSlot.OFFHAND){
 boolean sword=slot==EquipmentSlot.MAINHAND;
 stack.enchant(w.registryAccess().registryOrThrow(net.minecraft.core.registries.Registries.ENCHANTMENT).getHolderOrThrow(sword?net.minecraft.world.item.enchantment.Enchantments.SHARPNESS:net.minecraft.world.item.enchantment.Enchantments.PROTECTION),sword?5:4);}
 p.setItemSlot(slot,stack);
 }
 @SubscribeEvent public static void damage(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post e){
 if(phase==2 && e.getEntity() instanceof ServerPlayer p) report("damage tick="+rex.tickCount+" "+e.getSource().getMsgId()+" dealt="+e.getNewDamage()+" player="+p.getHealth()+" blocking="+p.isBlocking()+" distance="+p.distanceTo(rex));}
 @SubscribeEvent public static void server(ServerTickEvent.Post e)throws Exception{
 if(started && ++elapsed>6800){phase=-1;return;}
 if(!started||e.getServer().getPlayerList().getPlayers().isEmpty()||phase<0)return;
 var p=e.getServer().getPlayerList().getPlayers().getFirst();w=p.serverLevel();
 w.setDayTime(3500);
 if(phase==0&&!p.isDeadOrDying()&&p.onGround()&&++age==15){
 arena(p);
 equip(p,EquipmentSlot.HEAD,Items.NETHERITE_HELMET);
 equip(p,EquipmentSlot.CHEST,Items.NETHERITE_CHESTPLATE);
 equip(p,EquipmentSlot.LEGS,Items.NETHERITE_LEGGINGS);
 equip(p,EquipmentSlot.FEET,Items.NETHERITE_BOOTS);
 equip(p,EquipmentSlot.MAINHAND,Items.NETHERITE_SWORD);
 equip(p,EquipmentSlot.OFFHAND,Items.SHIELD);
 }
 if(phase==0&&age>=100){
 String id=scene%2==0?"boss_tyrant_trex":"boss_alpha_mammoth";
 rex=(EraBoss)BuiltInRegistries.ENTITY_TYPE.get(DinoWorld.id(id)).create(w);
 rex.moveTo(cx+.5,cy,cz+12.5,180,0);w.addFreshEntity(rex);
 phase=2;t=prev=rem=hit=0;hp=400;rage=false;
 report("start "+id+" mode="+p.gameMode.getGameModeForPlayer()+" difficulty="+w.getDifficulty()+" ai="+!rex.isNoAi()+" health="+p.getHealth()+" enchanted="+p.getMainHandItem().isEnchanted()+" pos="+p.position());
 }else if(phase==2){
 t++;
 if(rex.getHealth()!=hp){report("boss "+hp+" -> "+rex.getHealth()+" player="+p.getHealth());hp=rex.getHealth();hit++;}
 if(p.isDeadOrDying()||!rex.isAlive()||t>1800){
 report("END boss="+rex.getHealth()+" player="+p.getHealth()+" hits="+hit);
 if(rex.isAlive())rex.discard();
 phase=-1;return;}
 int k=field(rex,"skillTick"),r=field(read(rex,"phase"),"remaining"),a=field(rex,"transitionTicks");
 if(rex.isEnraged()&&!rage){rage=true;report("phase2 hp="+hp+" transition="+a);}
 if(k==0&&prev>0)report("skill prev="+prev+" windup="+r+" transition="+a+" ice="+p.getTicksFrozen()+" slow="+p.hasEffect(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN));
 int wait=field(read(rex,"phase"),"meleeReadyAt")-rex.tickCount;
 if(rem==1||wait>0)report("recovery="+wait+" entityTick="+rex.tickCount);
 if(rem==1)report("impact burn="+p.getRemainingFireTicks()+" ice="+p.getTicksFrozen());
 if(t%50==0)report("position "+p.position()+" range="+p.distanceTo(rex)+" blocking="+p.isBlocking()+" player="+p.getHealth());
 if(t==32||t==120||r==10)snap="test107_"+scene+"_"+t;
 prev=k;rem=r;
 }
 }
 @SubscribeEvent public static void tick(ClientTickEvent.Post e)throws Exception{
  var mc=Minecraft.getInstance();
  if(!started&&mc.screen instanceof TitleScreen && mc.getOverlay()==null){
   started=true;
   String folder=runId+"_"+scene;
   age=elapsed=exitDelay=0;
   phase=0;
   mc.getWindow().setWindowed(1280,720);
   mc.options.renderDistance().set(6);
   mc.options.simulationDistance().set(5);
   mc.options.framerateLimit().set(60);
   mc.options.setCameraType(CameraType.FIRST_PERSON);mc.options.hideGui=false;mc.options.fov().set(82);mc.options.pauseOnLostFocus=false;var entry=net.neoforged.fml.ModList.get().getModContainerById("dinoworld").orElseThrow().getModInfo();
   var path=entry.getOwningFile().getFile().getFilePath();
   check(java.nio.file.Files.isSameFile(path,new File(mc.gameDirectory,"mods/"+entry.getVersion()+".jar").toPath()),"Wrong mod");
   var flows=mc.createWorldOpenFlows();

   log("version="+entry.getVersion()+" source="+path);
   flows.createFreshLevel(folder,new LevelSettings(folder,GameType.SURVIVAL,false,Difficulty.NORMAL,true,
      new GameRules(),WorldDataConfiguration.DEFAULT),new WorldOptions(917323L,true,false),
      WorldPresets::createNormalWorldDimensions,mc.screen);
   return;
  }
  if(phase<0){
   mc.options.keyUp.setDown(false);
   mc.options.keyLeft.setDown(false);
   mc.options.keyUse.setDown(false);
   if(++exitDelay<40)return;
   if(mc.level!=null){
     log("saving trial "+scene);
     mc.level.disconnect();
     mc.disconnect(new net.minecraft.client.gui.screens.GenericMessageScreen(net.minecraft.network.chat.Component.translatable("menu.savingLevel")));
     mc.setScreen(new TitleScreen());
     exitDelay=0;
     return;
   }
   if(mc.getSingleplayerServer()!=null || mc.getConnection()!=null || !(mc.screen instanceof TitleScreen))return;
   log("disconnected trial "+scene);
   if(++scene>=4)mc.stop();
   else started=false;
   return;
  }
  if(mc.player==null||mc.level==null||mc.getOverlay()!=null)return;

 var o=mc.options;var p=mc.player;
 o.keyUp.setDown(false);o.keyLeft.setDown(false);o.keyUse.setDown(false);
 if(p.isDeadOrDying()){
 if(mc.screen instanceof net.minecraft.client.gui.screens.DeathScreen&&++frames==32){p.respawn();mc.setScreen(null);frames=0;}
 return;}
 if(phase!=2||mc.screen!=null)return;
 var m=mc.level.getEntitiesOfClass(EraBoss.class,p.getBoundingBox().inflate(45)).stream().findFirst().orElse(null);
 if(m==null)return;
 var d=m.position().subtract(p.position());
 p.setYRot((float)Math.toDegrees(Math.atan2(-d.x,d.z)));p.setXRot(0);
 boolean aim=mc.hitResult instanceof EntityHitResult h&&h.getEntity()==m;
 o.keyUp.setDown(!aim||(scene>=2?d.horizontalDistance()>3.5:d.horizontalDistance()<2.6));
 o.keyLeft.setDown(aim&&p.tickCount%90<32);
 if(p.getAttackStrengthScale(.5f)>=1&&aim){
 if(!p.isUsingItem())KeyMapping.click(o.keyAttack.getKey());
 }else if(d.horizontalDistance()<6.5){
 o.keyUse.setDown(true);
 }
 if(snap!=null){String n=snap;snap=null;shot(mc,n);}
 }
 static void shot(Minecraft mc,String n)throws Exception{
   try(var img=Screenshot.takeScreenshot(mc.getMainRenderTarget())){
    new File(mc.gameDirectory,"screenshots").mkdirs();
    img.writeToFile(new File(mc.gameDirectory,"screenshots/"+runId+"_"+n+".png"));
   }
 }
}