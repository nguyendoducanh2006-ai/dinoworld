package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.data.Species;
import com.dinoworldteam.dinoworld.gameplay.Care;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.Map;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.NaturalSpawner;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.server.MinecraftServer;

/** Limited extra natural spawn attempts in depleted era habitats. */
public final class EraEcology {
    private static final TagKey<Block> LAND_SPAWNABLE = TagKey.create(
            net.minecraft.core.registries.Registries.BLOCK, DinoWorld.id("era_land_spawnable"));

    // A sturdy roof in a flooded ruin can strand an entire land herd without forage.
    // Use the supplied view during world generation, never fetch neighbouring chunks.
    public static boolean landSpawnSurface(BlockState ground, boolean dry) {
        return dry && ground.is(LAND_SPAWNABLE);
    }

    // A river biome can extend up the valley wall. Check for a real pool at bank height.
    public static boolean nearPool(net.minecraft.world.level.LevelReader level, BlockPos site) {
        var cursor = new BlockPos.MutableBlockPos();
        for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++) {
            if (dx * dx + dz * dz > 16) continue;
            cursor.setWithOffset(site, dx, 0, dz);
            int cx=cursor.getX() >> 4, cz=cursor.getZ() >> 4;
            if (cx!=(site.getX() >> 4) || cz!=(site.getZ() >> 4)) {
                if (level instanceof ServerLevel server) {
                    if (server.getChunkSource().getChunkNow(cx,cz)==null) continue;
                } else if (!(level instanceof net.minecraft.server.level.WorldGenRegion region)
                        || !region.hasChunk(cx,cz)) continue;
            }
            // Look down from open air. Water under ice, a floor or a cave roof
            // is not a usable fishing spot for an animal standing on the bank.
            if (!level.getBlockState(cursor.above()).isAir()) continue;
            for (int y = 0; y >= -2; y--) {
                cursor.setY(site.getY() + y);
                var state=level.getBlockState(cursor);
                if (state.isAir()) continue;
                if (state.is(net.minecraft.world.level.block.Blocks.WATER)
                        && level.getBlockState(cursor.below()).is(net.minecraft.world.level.block.Blocks.WATER)) return true;
                break;
            }
        }
        return false;
    }

    private static final int KEEP_RADIUS=48;
    private static final int COUNT_RADIUS=64;
    private static final class Registry {
        static final Map<EntityType<?>,Species> SPECIES=DinoRegistry.ENTRIES.stream()
                .filter(e -> terrestrial(e.species()))
                .collect(Collectors.toUnmodifiableMap(e->e.type().get(),DinoRegistry.Entry::species));
    }

    private static boolean terrestrial(Species species) {
        return species!=null && species.hybrid()==null && !species.habitat().equals("aquatic")
                && !species.diet().equals("piscivore");
    }

    private EraEcology() {}

    public static boolean inEra(Level level) {
        var id=level.dimension().location();
        return id.getNamespace().equals(DinoWorld.ID)
                && (id.getPath().equals("dinosaur_era") || id.getPath().equals("ice_age_era"));
    }

    static boolean outsideRefuge(Level level,double distanceSquared) {
        return distanceSquared>KEEP_RADIUS*KEEP_RADIUS || !inEra(level) || DinoConfig.ERA_LIMIT.get()==0;
    }

    static int quota(int limit,int grazers,int hunters) {
        if (limit<=0) return 0;
        int count=grazers+hunters;
        if (count<limit) return Math.min(3,limit-count);
        // A full grazing herd must not permanently exclude terrestrial hunters.
        int desired=Math.min(limit/5,grazers/5);
        return grazers>=8 && count<limit*3 && hunters<desired ? 1 : 0;
    }

    static boolean eligible(Species species,int grazers,int hunters,int limit) {
        if (!terrestrial(species)) return false;
        if (!species.predator()) return grazers+hunters<limit && (hunters>0 || grazers<8);
        return grazers>=3*(hunters+1);
    }

    // Recovery should not keep replacing starving herds on barren rock.
    // Check the actual candidate, since vanilla offsets the pack from its initial position.
    static boolean suitableGround(Level level,BlockPos site,Species species) {
        if (level.getBlockState(site.below()).is(net.minecraft.world.level.block.Blocks.MAGMA_BLOCK)) return false;
        return species.predator() || Care.landPasture(level,site,true);
    }

    public static void tick(MinecraftServer server) {
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            tickPlayer(player);
        }
    }

    private static void tickPlayer(ServerPlayer player) {
        if (player.isSpectator() || !player.isAlive()
                || (player.tickCount+player.getId())%200!=0) return;
        var level=player.serverLevel();
        if (!inEra(level) || !level.getServer().isSpawningAnimals() || !level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)) return;
        int limit=DinoConfig.ERA_LIMIT.get();
        if (limit==0) return;
        var nearby=level.getEntitiesOfClass(Dinosaur.class,player.getBoundingBox().inflate(COUNT_RADIUS),
                d -> d.isAlive() && !d.museum() && d.owner()==null && Registry.SPECIES.containsKey(d.getType())
                        && player.distanceToSqr(d)<=COUNT_RADIUS*COUNT_RADIUS);
        int grazers=0;
        for (var d:nearby) if (!d.species().predator()) grazers++;
        int allowance=quota(limit,grazers,nearby.size()-grazers);
        if (allowance==0) return;
        var budget=new Budget(grazers,nearby.size()-grazers,allowance);
        trySurface(level,player.blockPosition(),budget,limit);
    }

    private static void trySurface(ServerLevel level,BlockPos center,Budget budget,int limit) {
        for (int i=0;i<6 && budget.remaining>0;i++) {
            double angle=level.random.nextDouble()*Math.PI*2;
            int range=29+level.random.nextInt(16);
            int x=center.getX()+(int)(Math.cos(angle)*range);
            int z=center.getZ()+(int)(Math.sin(angle)*range);
            var chunk=level.getChunkSource().getChunkNow(x>>4,z>>4);
            if (chunk==null) continue;
            int y=chunk.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,x&15,z&15)+1;
            var pos=new BlockPos(x,y,z);
            if (Math.abs(y-center.getY())>32 || !level.isNaturalSpawningAllowed(pos)
                    || !level.getWorldBorder().isWithinBounds(pos)) continue;
            // Vanilla selects biome entries, tests player distance, placement, light and collisions,
            // and dispatches NeoForge spawn events. Only the local budget replaces the global cap.
            NaturalSpawner.spawnCategoryForPosition(MobCategory.CREATURE,level,chunk,pos,
                    (type,site,ignored) -> budget.remaining>0 && level.getWorldBorder().isWithinBounds(site)
                            && site.closerThan(center,KEEP_RADIUS) && eligible(Registry.SPECIES.get(type),budget.grazers,budget.hunters,limit)
                            && suitableGround(level,site,Registry.SPECIES.get(type)),
                    (mob,ignored) -> {
                        budget.remaining--;
                        if (mob instanceof Dinosaur d && d.species().predator()) budget.hunters++;
                        else budget.grazers++;
                    });
        }
    }

    private static final class Budget {
        int grazers,hunters,remaining;
        Budget(int grazers,int hunters,int remaining) {
            this.grazers=grazers;
            this.hunters=hunters;
            this.remaining=remaining;
        }
    }
}
