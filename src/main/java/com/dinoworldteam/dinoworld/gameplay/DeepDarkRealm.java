package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.google.gson.Gson;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.levelgen.structure.templatesystem.*;
import net.minecraft.world.level.saveddata.SavedData;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;

/** Persistent Sculk Abyss hub, per-player return points, and final arena boss spawn. */
public final class DeepDarkRealm {
    public static final ResourceKey<Level> KEY=ResourceKey.create(Registries.DIMENSION,DinoWorld.id("deep_dark_realm"));
    public static final String RETURN_TAG="DinoWorldSculkReturn";
    public record Placement(String template,int[] origin){}
    public record Layout(int[] entry,int[] returnGate,int[] arenaCenter,List<Placement> structures){}
    public static final Layout LAYOUT=loadLayout();
    private static Layout loadLayout() {
        try(var in=new InputStreamReader(Objects.requireNonNull(DeepDarkRealm.class.getResourceAsStream("/dinoworld/deep_dark_realm.json")),StandardCharsets.UTF_8)) {
            return new Gson().fromJson(in,Layout.class);
        }catch(java.io.IOException e){throw new java.io.UncheckedIOException(e);}
    }
    public static BlockPos pos(int[] a){return new BlockPos(a[0],a[1],a[2]);}
    static final class Hub extends SavedData {
        boolean built;
        boolean bossSpawned;
        int placed;
        int lastBuildTick = -1;
        long retrySpawnAt;

        boolean spawnBoss(ServerLevel world, BlockPos arena) {
            if (bossSpawned) return true;
            if (world.getGameTime() < retrySpawnAt) return false;
            if (!EndgameBossGear.spawnSovereign(world, arena)) {
                retrySpawnAt = world.getGameTime() + 40;
                return false;
            }
            bossSpawned = true;
            setDirty();
            return true;
        }
        int checkedTemplates;
        @Override public CompoundTag save(CompoundTag tag,HolderLookup.Provider registries){tag.putBoolean("Built",built);tag.putInt("Placed",placed);tag.putBoolean("BossSpawned",bossSpawned);return tag;}
        static Hub load(CompoundTag tag,HolderLookup.Provider registries){var hub=new Hub();hub.built=tag.getBoolean("Built");hub.placed=tag.getInt("Placed");hub.bossSpawned=tag.getBoolean("BossSpawned");return hub;}
    }
    public static void register() {
        ServerPlayerEvents.COPY_FROM.register((oldPlayer, newPlayer, alive) -> {
            var old = DinoPersistentData.get(oldPlayer).getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
            if (old.contains(RETURN_TAG)) {
                var data = DinoPersistentData.get(newPlayer);
                var saved = data.getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);
                saved.put(RETURN_TAG, old.getCompound(RETURN_TAG).copy());
                data.put(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG, saved);
            }
        });
    }
    static boolean placeHubTemplate(ServerLevel world, BlockPos start, StructureTemplate template) {
        var settings = new StructurePlaceSettings().setIgnoreEntities(true);
        var bounds = template.getBoundingBox(settings, start);
        for (int x = bounds.minX() >> 4; x <= bounds.maxX() >> 4; x++) {
            for (int z = bounds.minZ() >> 4; z <= bounds.maxZ() >> 4; z++) {
                var chunk = world.getChunk(x, z);
                // A freshly loaded chunk can still hold worldgen DUMMY tags. Resolve them
                // against the original blocks so vanilla removes their entities on replacement.
                for (var pos : chunk.getBlockEntitiesPos()) {
                    if (bounds.isInside(pos) && chunk.getBlockEntityNbt(pos) != null
                            && chunk.getBlockState(pos).hasBlockEntity()) {
                        chunk.getBlockEntity(pos);
                    }
                }
            }
        }
        return template.placeInWorld(world, start, start, settings, world.random, Block.UPDATE_CLIENTS);
    }

    private static StructureTemplate resolve(ServerLevel world, Placement placement) {
        return world.getStructureManager().get(DinoWorld.id(placement.template())).orElseThrow();
    }

    private static boolean prepare(ServerLevel world, Placement placement, StructureTemplate template) {
        var start = pos(placement.origin());
        var size = template.getSize();
        // Include the one-block border used by neighbour updates.
        return DestinationChunks.ready(world, start.getX()-1, start.getZ()-1,
                start.getX()+size.getX(), start.getZ()+size.getZ());
    }

    /** False while the gate must wait. Progress belongs to the realm, not the player. */
    public static boolean ensureHub(ServerLevel world) {
        if(!world.dimension().equals(KEY))throw new IllegalArgumentException("Sculk hub only belongs in its realm");
        var hub=world.getDataStorage().computeIfAbsent(new SavedData.Factory<>(Hub::new,Hub::load,null),"dinoworld_sculk_hub");
        if(!hub.built) {
            int tick = world.getServer().getTickCount();
            if (hub.lastBuildTick == tick) return false;
            hub.lastBuildTick = tick;
            var placements = LAYOUT.structures();
            // Decode at most one new NBT template per tick, overlapping generation with
            // the next lookup. Validate every template before the first world mutation.
            if (hub.checkedTemplates < placements.size()) {
                var next = placements.get(hub.checkedTemplates);
                prepare(world, next, resolve(world, next));
                hub.checkedTemplates++;
                return false;
            }
            boolean ready = true;
            for (int i = hub.placed; i < placements.size(); i++) {
                var next = placements.get(i);
                ready &= prepare(world, next, resolve(world, next));
            }
            if (!ready) return false;
            var p = placements.get(hub.placed);
            if (!placeHubTemplate(world, pos(p.origin()), resolve(world, p)))
                throw new IllegalStateException("Cannot place Sculk hub template "+p.template());
            hub.placed++;
            hub.built = hub.placed == placements.size();
            hub.setDirty();
            if (!hub.built) return false;
        }
        if(!hub.bossSpawned && !(world.getServer() instanceof net.minecraft.gametest.framework.GameTestServer)) {
            BlockPos arena=pos(LAYOUT.arenaCenter());
            if (!DestinationChunks.around(world, arena, 4)) return false;
            return hub.spawnBoss(world, arena);
        }
        return true;
    }
    public static boolean isSafe(ServerLevel world,BlockPos pos) {
        return DestinationChunks.isSafe(world, pos);
    }
    public static Optional<BlockPos> safeLanding(ServerLevel world,BlockPos near) {
        return DestinationChunks.findLanding(world, near, 12, 6);
    }
    static CompoundTag returnData(Player player) {
        return com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(player).getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG).getCompound(RETURN_TAG);
    }
    private static void saveReturn(ServerPlayer player,BlockPos origin) {
        var data=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(player);var persisted=data.getCompound(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG);var back=new CompoundTag();
        back.putLong("Pos",origin.asLong());back.putFloat("Yaw",player.getYRot());
        persisted.put(RETURN_TAG,back);data.put(com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.PERSISTED_NBT_TAG,persisted);
    }
    public static boolean travel(ServerPlayer player) {
        if(player.isOnPortalCooldown())return false;
        if(player.isPassenger()||player.isVehicle()) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_dismount"),true);player.setPortalCooldown(40);return false;
        }
        var source=player.serverLevel();boolean returning=source.dimension().equals(KEY);
        if(!returning&&!source.dimension().equals(Level.OVERWORLD))return false;
        var target=player.server.getLevel(returning?Level.OVERWORLD:KEY);
        if(target==null) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_unavailable"),true);player.setPortalCooldown(40);return false;
        }
        BlockPos near;
        if(returning) {
            var back=returnData(player);
            near=back.contains("Pos")?BlockPos.of(back.getLong("Pos")):target.getSharedSpawnPos();
        } else {
            near=pos(LAYOUT.entry());
            if (!ensureHub(target)) {
                DestinationChunks.waiting(player);
                return false;
            }
        }
        var dest = DestinationChunks.landingFor(player, target, near, 12, 6);
        if (dest.isEmpty()) return false;
        if(!returning)saveReturn(player,player.blockPosition());
        float yaw=returning?returnData(player).getFloat("Yaw"):0f;
        var p=dest.get();player.setPortalCooldown(100);
        player.teleportTo(target,p.getX()+.5,p.getY(),p.getZ()+.5,yaw,0);
        player.setDeltaMovement(0,0,0);player.fallDistance=0;
        if(!returning)player.displayClientMessage(Component.translatable("msg.dinoworld.sculk_ready"),false);
        return true;
    }
}
