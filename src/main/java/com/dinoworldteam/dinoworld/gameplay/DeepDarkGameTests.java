package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.test.GameTestPlayers;
import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.core.*;
import net.minecraft.core.registries.*;
import net.minecraft.gametest.framework.*;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.*;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.phys.*;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;

public class DeepDarkGameTests implements FabricGameTest {
    private static UseOnContext context(Level w,net.minecraft.world.entity.player.Player p,ItemStack key,BlockPos pos) {
        p.setItemInHand(InteractionHand.MAIN_HAND,key);
        return new UseOnContext(w,p,InteractionHand.MAIN_HAND,key,new BlockHitResult(Vec3.atCenterOf(pos),Direction.NORTH,pos,false));
    }
    private static AncientCityPortal.Frame frame(Level w,BlockPos base,Direction.Axis axis) {
        var f=new AncientCityPortal.Frame(base,axis);
        for(int x=0;x<22;x++)for(int y=0;y<8;y++)
            w.setBlock(f.at(x,y),(x==0||x==21||y==0||y==7?Blocks.REINFORCED_DEEPSLATE:Blocks.AIR).defaultBlockState(),2);
        return f;
    }
    @GameTest(template = "dinoworld:empty",timeoutTicks=1200)
    public void ancientCityKeyActivatesFrame(GameTestHelper t) {
        var w=t.getLevel();var p=t.makeMockPlayer(GameType.SURVIVAL);
        for(var axis:new Direction.Axis[]{Direction.Axis.X,Direction.Axis.Z}) {
            var base=t.absolutePos(new BlockPos(2,6,axis==Direction.Axis.X?2:6));
            var f=frame(w,base,axis);var key=new ItemStack(Expansion.item("deep_dark_portal_key"),3);
            var ctx=context(w,p,key,base);
            var obstruction=f.at(10,2);w.setBlockAndUpdate(obstruction,Blocks.CHEST.defaultBlockState());
            t.assertTrue(!key.getItem().useOn(ctx).consumesAction()&&key.getCount()==3,"Blocked portal cannot spend key");
            t.assertTrue(w.getBlockState(obstruction).is(Blocks.CHEST),"Do not replace containers");
            w.removeBlock(obstruction,false);
            w.removeBlock(f.at(5,7),false);
            t.assertTrue(!key.getItem().useOn(ctx).consumesAction()&&key.getCount()==3,"Broken frame cannot spend key");
            w.setBlockAndUpdate(f.at(5,7),Blocks.REINFORCED_DEEPSLATE.defaultBlockState());
            t.assertTrue(key.getItem().useOn(ctx).consumesAction()&&key.getCount()==2,"Complete frame consumes one key");
            for(int x=1;x<21;x++)for(int y=1;y<7;y++)t.assertTrue(w.getBlockState(f.at(x,y)).is(AncientCityPortal.gate()),"All 120 gate cells active");
            key.getItem().useOn(ctx);t.assertTrue(key.getCount()==2,"Already-active portal is free");
            w.removeBlock(f.at(0,3),false);
            t.assertTrue(w.getBlockState(f.at(1,3)).isAir(),"Broken border collapses portal");
        }
        t.succeed();
    }
    @GameTest(template = "dinoworld:empty",timeoutTicks=1200)
    public void recognizeVanillaCityFrames(GameTestHelper t) {
        var w=t.getLevel();
        var origin=t.absolutePos(new BlockPos(2,8,2));
        for(int i=1;i<=3;i++)for(var rot:Rotation.values()) {
            var template=w.getStructureManager().get(net.minecraft.resources.ResourceLocation.withDefaultNamespace("ancient_city/city_center/city_center_"+i)).orElseThrow();
            var settings=new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setRotation(rot);
            BlockPos clicked=null;
            var placed=new java.util.ArrayList<BlockPos>();
            for(var b:template.filterBlocks(origin,settings,Blocks.REINFORCED_DEEPSLATE)) {
                w.setBlock(b.pos(),Blocks.REINFORCED_DEEPSLATE.defaultBlockState(),2);clicked=b.pos();placed.add(b.pos());
            }
            for(var b:template.filterBlocks(origin,settings,Blocks.JIGSAW))
                if(b.nbt()!=null&&b.nbt().getString("final_state").equals("minecraft:reinforced_deepslate")) {
                    w.setBlock(b.pos(),Blocks.REINFORCED_DEEPSLATE.defaultBlockState(),2);placed.add(b.pos());
                }
            t.assertTrue(clicked!=null&&AncientCityPortal.findFrame(w,clicked)!=null,"Actual vanilla city "+i+" rotation "+rot);
            for(var bp:placed)w.removeBlock(bp,false);
        }
        t.succeed();
    }
    // GameTestServer runs unpaced ticks while chunk workers generate the destinations.
    @GameTest(batch="sculkTravel",template = "dinoworld:empty",timeoutTicks=60000)
    public void sculkTravelReturnAndIsolation(GameTestHelper t) {
        var origin=t.getLevel();var realm=origin.getServer().getLevel(DeepDarkRealm.KEY);
        t.assertTrue(realm!=null&&!realm.dimensionType().hasSkyLight()&&realm.dimensionType().hasCeiling(),"Loaded cavern realm");
        t.assertTrue(!TimeTravel.isEra(realm)&&TimeTravel.ensureBossSectorAt(realm,1,0,false)==null,"No old boss sectors in new realm");
        var p=GameTestPlayers.creative(t);
        var source=t.absolutePos(new BlockPos(2,5,2));
        for(int x=-3;x<=3;x++)for(int z=-3;z<=3;z++)origin.setBlock(source.offset(x,-1,z),Blocks.DEEPSLATE_BRICKS.defaultBlockState(),2);
        p.setPos(source.getX()+.5,source.getY(),source.getZ()+.5);p.setPortalCooldown(0);
        t.startSequence().thenWaitUntil(()->{
            t.assertTrue(DeepDarkRealm.travel(p)&&p.serverLevel()==realm,"Enter Sculk realm");
        }).thenExecute(()->{
            t.assertTrue(DeepDarkRealm.isSafe(realm,p.blockPosition()),"Safe landing in cavern, not roof/void");
            t.assertTrue(!DeepDarkRealm.travel(p),"Cooldown prevents bounce");
            var gate=DeepDarkRealm.pos(DeepDarkRealm.LAYOUT.returnGate());
            t.assertTrue(realm.getBlockState(gate).is(AncientCityPortal.gate()),"Return gate exists");
            var marker=DeepDarkRealm.pos(DeepDarkRealm.LAYOUT.entry()).offset(2,0,2);
            realm.setBlockAndUpdate(marker,Blocks.GOLD_BLOCK.defaultBlockState());DeepDarkRealm.ensureHub(realm);
            t.assertTrue(realm.getBlockState(marker).is(Blocks.GOLD_BLOCK),"Hub initialized once; keep player edits");
            realm.removeBlock(marker,false);
            var snapshot=DeepDarkRealm.returnData(p).copy();
            var other=GameTestPlayers.creative(t);
            var second=source.east(20);origin.setBlockAndUpdate(second.below(),Blocks.DEEPSLATE_BRICKS.defaultBlockState());
            other.setPos(second.getX()+.5,second.getY(),second.getZ()+.5);other.setPortalCooldown(0);
            t.assertTrue(DeepDarkRealm.travel(other),"Second player enters");
            t.assertTrue(DeepDarkRealm.returnData(p).equals(snapshot),"Second player does not overwrite first return");
            other.setPortalCooldown(0);t.assertTrue(DeepDarkRealm.travel(other)&&other.blockPosition().closerThan(second,3),"Second player returns to own city");
            p.setPortalCooldown(0);realm.getBlockState(gate).entityInside(realm,gate,p);
            t.assertTrue(p.serverLevel()==origin&&p.blockPosition().closerThan(source,4),"Gate returns first player to own city");
            t.assertTrue(DeepDarkRealm.isSafe(origin,p.blockPosition()),"Safe return landing");
            // Missing-floor destination must not be treated as a safe roof fallback.
            t.assertTrue(DeepDarkRealm.safeLanding(realm,new BlockPos(0,230,0)).isEmpty(),"Reject solid roof destination");
        }).thenIdle(20).thenSucceed();
    }
    // GameTest waits only for the chunks intersecting the 3x3 template. Use
    // separate heights so neighboring tests cannot hit or collect each other's entities.
    private static BlockPos arena(GameTestHelper t, int height) {
        var anchor=t.absolutePos(new BlockPos(1,height,1));
        var center=new ChunkPos(anchor).getMiddleBlockPosition(anchor.getY());
        t.assertTrue(t.getLevel().isPositionEntityTicking(center),"Inactive test arena at "+center);
        return center;
    }

    @GameTest(template = "dinoworld:empty",timeoutTicks=1200)
    public void scarabDropsAndRecipe(GameTestHelper t) {
        var w=t.getLevel();var player=t.makeMockPlayer(GameType.SURVIVAL);
        for(boolean ice:new boolean[]{false,true}) {
            var pos=arena(t,ice?72:56);
            var boss=(ice?TimeTravel.ALPHA:TimeTravel.TYRANT).get().create(w);
            boss.moveTo(pos.getX()+.5,pos.getY(),pos.getZ()+.5);boss.setNoAi(true);t.assertTrue(w.addFreshEntity(boss),"Could not add boss at "+pos);
            boss.hurt(w.damageSources().playerAttack(player),10000);
            var drops=w.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class,new AABB(pos).inflate(5));
            var scarab=Expansion.item(ice?"mammoth_scarab":"tyrant_scarab");
            t.assertTrue(drops.stream().filter(e->e.getItem().is(scarab)).mapToInt(e->e.getItem().getCount()).sum()==1,
                    "Boss drops exactly 1 scarab (drops="+drops.size()+", dead="+boss.isDeadOrDying()+", lt="+boss.getLootTable()+")");
            t.assertTrue(drops.stream().anyMatch(e->e.getItem().is(Expansion.item(ice?"mammoth_tusk_trophy":"tyrant_skull_trophy"))),"Keep existing trophy drop");
            drops.forEach(Entity->Entity.discard());boss.discard();
        }
        var items=new java.util.ArrayList<ItemStack>();
        for(char c:"TETENEMEM".toCharArray())items.add(new ItemStack(switch(c) {
            case 'T'->Expansion.item("tyrant_scarab");case 'M'->Expansion.item("mammoth_scarab");
            case 'E'->Items.ECHO_SHARD;default->Items.NETHER_STAR;
        }));
        var recipe=w.getRecipeManager().getAllRecipesFor(net.minecraft.world.item.crafting.RecipeType.CRAFTING).stream()
                .filter(r->r.id().equals(DinoWorld.id("deep_dark_portal_key"))).findFirst().orElseThrow().value();
        var input=net.minecraft.world.item.crafting.CraftingInput.of(3,3,items);
        t.assertTrue(recipe.matches(input,w)&&recipe.assemble(input,w.registryAccess()).is(Expansion.item("deep_dark_portal_key")),"Exact 2+2 scarab crafting");
        items.set(8,new ItemStack(Expansion.item("tyrant_scarab")));
        t.assertTrue(!recipe.matches(net.minecraft.world.item.crafting.CraftingInput.of(3,3,items),w),"Cannot substitute 3 Tyrant + 1 Mammoth");
        t.succeed();
    }

    @GameTest(template = "dinoworld:empty",timeoutTicks=1200)
    public void sculkSovereignWeakPointAndDrops(GameTestHelper t) {
        var w=t.getLevel();
        var pos=arena(t,40);
        var boss=EndgameBossGear.SCULK_SOVEREIGN.get().create(w);
        t.assertTrue(boss!=null,"Create SculkSovereignBoss");
        boss.moveTo(pos.getX()+.5,pos.getY(),pos.getZ()+.5,0f,0f);
        boss.setNoAi(true);
        t.assertTrue(w.addFreshEntity(boss),"Could not add boss at "+pos);

        t.assertTrue(boss.getMaxHealth()==1000.0f,"Boss HP 1000");
        t.assertTrue(boss.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR)==24.0,"Boss Armor 24");
        t.assertTrue(boss.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR_TOUGHNESS)==12.0,"Boss Toughness 12");

        var attacker=t.makeMockPlayer(GameType.SURVIVAL);
        attacker.setPos(pos.getX()+.5,pos.getY(),pos.getZ()+2.5);

        // 1) Closed armored shell reduces incoming damage by 65%
        float hpBefore=boss.getHealth();
        boss.hurt(w.damageSources().playerAttack(attacker),100.0f);
        float closedDmg=hpBefore-boss.getHealth();
        t.assertTrue(closedDmg>0.0f && closedDmg<25.0f && !boss.isStaggered(),"Closed shell must heavily mitigate dmg, got "+closedDmg);

        // 2) Apex tranq dart tag exposes Resonant Echo Core
        var dart=new net.minecraft.world.entity.projectile.Arrow(w,attacker,new ItemStack(Items.ARROW),null);
        dart.addTag("dw_apex_dart");
        com.dinoworldteam.dinoworld.DinoWorld.handleProjectileImpact(dart,new EntityHitResult(boss));
        t.assertTrue(boss.isCoreExposed(),"Apex dart must expose Echo Core");

        // 3) Exposed frontal strike deals 2.5x damage, staggers boss, heals & buffs player
        attacker.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.DARKNESS,120,0));
        attacker.setHealth(12.0f);
        boss.invulnerableTime=0;
        float hpBeforeWeak=boss.getHealth();
        boss.hurt(w.damageSources().playerAttack(attacker),100.0f);
        float weakDmg=hpBeforeWeak-boss.getHealth();
        t.assertTrue(weakDmg>closedDmg*4.0f,"Exposed frontal weak-point dmg ("+weakDmg+") must dwarf closed dmg ("+closedDmg+")");
        t.assertTrue(boss.isStaggered(),"Weak-point strike must stagger boss");
        t.assertTrue(!attacker.hasEffect(net.minecraft.world.effect.MobEffects.DARKNESS),"Core strike clears Darkness");
        t.assertTrue(attacker.getHealth()>12.0f && attacker.hasEffect(net.minecraft.world.effect.MobEffects.ABSORPTION),"Core strike heals & grants Absorption");

        // 4) Defeat boss and verify 4..6 Abyssal Boss Scale drops
        boss.invulnerableTime=0;
        boss.hurt(w.damageSources().genericKill(),10000.0f);
        t.assertTrue(boss.isDeadOrDying(),"Sculk Sovereign survived the lethal hit");
        var drops=w.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class,new AABB(pos).inflate(6));
        var scale=Expansion.item("abyssal_boss_scale");
        int count=drops.stream().filter(e->e.getItem().is(scale)).mapToInt(e->e.getItem().getCount()).sum();
        t.assertTrue(count>=4 && count<=6,"Boss must drop 4..6 Abyssal Boss Scales, got "+count);
        drops.forEach(net.minecraft.world.entity.Entity::discard);
        dart.discard();
        boss.discard();
        t.startSequence().thenIdle(20).thenSucceed();
    }

    @GameTest(template = "dinoworld:empty",timeoutTicks=1200)
    public void scarabAndAbyssalEndgameGear(GameTestHelper t) {
        var w=t.getLevel();
        var scarabChest=(ArmorItem)Expansion.item("scarab_chestplate");
        var scarabHelm=(ArmorItem)Expansion.item("scarab_helmet");
        var scarabLegs=(ArmorItem)Expansion.item("scarab_leggings");
        var scarabBoots=(ArmorItem)Expansion.item("scarab_boots");
        int scarabTotalDef=scarabHelm.getDefense()+scarabChest.getDefense()+scarabLegs.getDefense()+scarabBoots.getDefense();
        t.assertTrue(scarabChest.getDefense()==15 && scarabTotalDef==44,"Scarab chest=15, total=44");
        t.assertTrue(new ItemStack(scarabChest).getMaxDamage()==1920,"Scarab chest durability 1920");

        var abyssChest=(ArmorItem)Expansion.item("abyssal_scale_chestplate");
        var abyssHelm=(ArmorItem)Expansion.item("abyssal_scale_helmet");
        var abyssLegs=(ArmorItem)Expansion.item("abyssal_scale_leggings");
        var abyssBoots=(ArmorItem)Expansion.item("abyssal_scale_boots");
        int abyssTotalDef=abyssHelm.getDefense()+abyssChest.getDefense()+abyssLegs.getDefense()+abyssBoots.getDefense();
        t.assertTrue(abyssChest.getDefense()==20 && abyssTotalDef==58,"Abyssal chest=20, total=58");
        t.assertTrue(new ItemStack(abyssChest).getMaxDamage()==4480,"Abyssal chest durability 4480");

        var scarabSwordStack=new ItemStack(Expansion.item("scarab_greatsword"));
        var abyssSwordStack=new ItemStack(Expansion.item("abyssal_echo_greatsword"));
        t.assertTrue(Math.abs(swordAttackMod(scarabSwordStack)-19.0)<0.01,"Scarab greatsword = +19 (+1 base = 20 DMG)");
        t.assertTrue(Math.abs(swordAttackMod(abyssSwordStack)-31.0)<0.01,"Abyssal greatsword = +31 (+1 base = 32 DMG)");

        // Test Primordial Scarab armor fire immunity & greatsword dual fire+slowness
        var player=t.makeMockPlayer(GameType.SURVIVAL);
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD,new ItemStack(scarabHelm));
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.CHEST,new ItemStack(scarabChest));
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.LEGS,new ItemStack(scarabLegs));
        player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.FEET,new ItemStack(scarabBoots));
        t.assertTrue(!player.hurt(w.damageSources().inFire(),6.0f),"Full Scarab set blocks fire damage");

        var dummy=net.minecraft.world.entity.EntityType.HUSK.create(w);
        var dPos=arena(t,24).north(3);
        dummy.moveTo(dPos.getX()+.5,dPos.getY(),dPos.getZ()+.5);
        dummy.setNoAi(true);
        t.assertTrue(w.addFreshEntity(dummy),"Could not spawn Sonic Slash target");
        try {
            t.assertTrue(w.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class,
                    dummy.getBoundingBox()).contains(dummy),"Sonic Slash target missing from entity lookup at "+dPos);
            scarabSwordStack.getItem().hurtEnemy(scarabSwordStack,dummy,player);
            t.assertTrue(dummy.isOnFire() && dummy.hasEffect(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN),"Scarab greatsword ignites & frost-slows");

            // Test Sonic Slash with the full Abyssal set.
            player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD,new ItemStack(abyssHelm));
            player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.CHEST,new ItemStack(abyssChest));
            player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.LEGS,new ItemStack(abyssLegs));
            player.setItemSlot(net.minecraft.world.entity.EquipmentSlot.FEET,new ItemStack(abyssBoots));
            player.setPos(dPos.getX()+.5,dPos.getY(),dPos.getZ()-3.5);
            player.lookAt(net.minecraft.commands.arguments.EntityAnchorArgument.Anchor.EYES,dummy.position().add(0,1.0,0));
            player.setItemInHand(InteractionHand.MAIN_HAND,abyssSwordStack);
            float dHp=dummy.getHealth();
            abyssSwordStack.getItem().use(w,player,InteractionHand.MAIN_HAND);
            t.assertTrue(dummy.getHealth()<dHp,"Sonic Slash missed the visible target at "+dPos);
            t.assertTrue(player.getCooldowns().isOnCooldown(abyssSwordStack.getItem()),"Missing Sonic Slash cooldown");
            var retry=abyssSwordStack.getItem().use(w,player,InteractionHand.MAIN_HAND);
            t.assertTrue(retry.getResult()==InteractionResult.PASS,"Sonic Slash ignored its cooldown");
        } finally {
            dummy.discard();
        }
        t.startSequence().thenIdle(20).thenSucceed();
    }

    private static double swordAttackMod(ItemStack stack) {
        var mods=stack.getOrDefault(net.minecraft.core.component.DataComponents.ATTRIBUTE_MODIFIERS,net.minecraft.world.item.component.ItemAttributeModifiers.EMPTY).modifiers();
        return mods.stream().filter(e->e.attribute().equals(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE))
                .mapToDouble(e->e.modifier().amount()).sum();
    }
}
