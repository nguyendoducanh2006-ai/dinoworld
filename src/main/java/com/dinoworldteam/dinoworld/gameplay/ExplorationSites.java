package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Interactive exploration site blocks, museum boss trophies, ancient traps, and paleontologist bartering.
 */
public final class ExplorationSites {
    public static final BooleanProperty HARVESTED = BooleanProperty.create("harvested");
    public static final IntegerProperty SPECIMEN = IntegerProperty.create("specimen", 0, 6);
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;

    public static final int DEFAULT_TROPHY_AURA_RADIUS = 16;
    private static final int TRAP_COOLDOWN_TICKS = 60;
    private static final String TRAP_COOLDOWN_TAG = "dw_trap_plate_cd";
    private static final String DESK_TRADE_COUNT_TAG = "dw_desk_trades";
    private static final String TAG_CONTRACT_DONE_DAY = "dw_contract_done_day";
    private static final String TAG_CONTRACT_STREAK = "dw_contract_streak";
    private static final String TAG_CONTRACT_REROLL_DAY = "dw_contract_reroll_day";
    private static final String TAG_CONTRACT_REROLL_OFFSET = "dw_contract_reroll_offset";

    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, DinoWorld.ID);

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<PedestalBlockEntity>> PEDESTAL_BE =
            BLOCK_ENTITIES.register("fossil_display_pedestal", () -> BlockEntityType.Builder.of(
                    PedestalBlockEntity::new,
                    resolveBlocks("fossil_display_pedestal")
            ).build(null));

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<TrophyBlockEntity>> TROPHY_BE =
            BLOCK_ENTITIES.register("boss_trophy", () -> BlockEntityType.Builder.of(
                    TrophyBlockEntity::new,
                    resolveBlocks("tyrant_skull_trophy", "mammoth_tusk_trophy")
            ).build(null));

    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<BroodNest.Contents>> BROOD =
            BLOCK_ENTITIES.register(BroodNest.ID, () -> BlockEntityType.Builder.of(
                    BroodNest.Contents::new, resolveBlocks(BroodNest.ID)).build(null));

    private ExplorationSites() {}

    public static void register(IEventBus bus) {
        BLOCK_ENTITIES.register(bus);
        NeoForge.EVENT_BUS.addListener(ExplorationSites::onLivingDrops);
    }

    public static Block block(String name, BlockBehaviour.Properties props) {
        return switch (name) {
            case BroodNest.ID -> new BroodNest();
            case "wild_dino_nest" -> new WildDinoNestBlock(props.noOcclusion().randomTicks().sound(SoundType.GRASS));
            case "ancient_trap_plate" -> new AncientTrapPlateBlock(props.noOcclusion().sound(SoundType.STONE));
            case "tyrant_skull_trophy", "mammoth_tusk_trophy" ->
                    new TrophyBlock(name.equals("mammoth_tusk_trophy"), props.noOcclusion().sound(SoundType.BONE_BLOCK));
            case "fossil_display_pedestal" -> new PedestalBlock(props.noOcclusion().sound(SoundType.STONE));
            case "paleontologist_desk" -> new PaleontologistDeskBlock(props.noOcclusion().sound(SoundType.WOOD));
            default -> new Block(props);
        };
    }

    private static Block[] resolveBlocks(String... ids) {
        List<Block> resolved = new ArrayList<>();
        for (String id : ids) {
            Block b = BuiltInRegistries.BLOCK.get(DinoWorld.id(id));
            if (b != Blocks.AIR) {
                resolved.add(b);
            }
        }
        return resolved.toArray(Block[]::new);
    }

    // --- Boss Trophy Drops & Aura Hooks ---

    private static void onLivingDrops(LivingDropsEvent event) {
        if (event.getEntity() instanceof EraBoss boss && !boss.level().isClientSide) {
            ItemStack trophy = bossTrophyDrop(boss);
            if (!trophy.isEmpty()) {
                event.getDrops().add(new ItemEntity(
                        boss.level(),
                        boss.getX(),
                        boss.getY() + 0.5,
                        boss.getZ(),
                        trophy
                ));
            }
        }
    }

    public static ItemStack bossTrophyDrop(EraBoss boss) {
        if (boss == null) return ItemStack.EMPTY;
        Item trophy = Expansion.item(boss.frost ? "mammoth_tusk_trophy" : "tyrant_skull_trophy");
        return trophy == Items.AIR ? ItemStack.EMPTY : new ItemStack(trophy);
    }

    public static boolean hasTrophyAura(Level level, BlockPos pos) {
        return hasTrophyAura(level, pos, DEFAULT_TROPHY_AURA_RADIUS);
    }

    public static boolean hasTrophyAura(Level level, BlockPos pos, int radius) {
        if (level == null || pos == null || radius < 0) return false;
        int rSq = radius * radius;
        int minCx = (pos.getX() - radius) >> 4;
        int maxCx = (pos.getX() + radius) >> 4;
        int minCz = (pos.getZ() - radius) >> 4;
        int maxCz = (pos.getZ() + radius) >> 4;
        for (int cx = minCx; cx <= maxCx; cx++) {
            for (int cz = minCz; cz <= maxCz; cz++) {
                LevelChunk chunk = level.getChunkSource().getChunkNow(cx, cz);
                if (chunk == null) continue;
                for (BlockEntity be : chunk.getBlockEntities().values()) {
                    if (be instanceof TrophyBlockEntity && be.getBlockPos().distSqr(pos) <= rSq) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    /** Applies one trophy aura pulse around {@code pos}, healing and calming tamed dinosaurs. */
    public static int applyTrophyAuraTick(ServerLevel level, BlockPos pos, int radius) {
        if (level == null || pos == null || radius <= 0) return 0;
        AABB box = new AABB(pos).inflate(radius);
        int rSq = radius * radius;
        int buffed = 0;
        for (Dinosaur dino : level.getEntitiesOfClass(Dinosaur.class, box,
                d -> d.isAlive() && !d.museum() && d.owner() != null)) {
            if (dino.blockPosition().distSqr(pos) > rSq) continue;
            boolean changed = false;
            if (dino.getHealth() < dino.getMaxHealth()) {
                dino.heal(1.0f);
                changed = true;
            }
            if (dino.friendliness() < 100) {
                Care.changeFriendliness(dino, 1);
                changed = true;
            }
            if (changed) {
                level.sendParticles(ParticleTypes.HEART,
                        dino.getX(), dino.getY() + dino.getBbHeight() + 0.25, dino.getZ(),
                        1, 0.2, 0.2, 0.2, 0.01);
            }
            buffed++;
        }
        return buffed;
    }

    /** Bonus incubator temperature (+25% warmth) when near a museum boss trophy. */
    public static int incubatorBonusTemp(Level level, BlockPos pos) {
        return hasTrophyAura(level, pos, DEFAULT_TROPHY_AURA_RADIUS) ? 6 : 0;
    }

    /** Fail-chance multiplier (50% reduced failure risk) when near a museum boss trophy. */
    public static double incubatorFailMultiplier(Level level, BlockPos pos) {
        return hasTrophyAura(level, pos, DEFAULT_TROPHY_AURA_RADIUS) ? 0.5 : 1.0;
    }

    /** Progress step (+25% speed every 4th tick) when near a museum boss trophy. */
    public static int incubatorSpeedStep(Level level, BlockPos pos, long gameTime) {
        return hasTrophyAura(level, pos, DEFAULT_TROPHY_AURA_RADIUS) && gameTime % 4L == 0L ? 2 : 1;
    }

    // --- Wild Nest Helpers ---

    public static ItemStack rollNestEgg(ServerLevel level, BlockPos pos) {
        String dimPath = level.dimension().location().getPath();
        boolean ice = dimPath.equals("ice_age_era")
                || (!dimPath.equals("dinosaur_era") && level.getBiome(pos).value().coldEnoughToSnow(pos));
        List<DinoRegistry.Entry> pool = DinoRegistry.ENTRIES.stream()
                .filter(e -> e.species().hybrid() == null
                        && Expansion.ice(e.species()) == ice
                        && !e.species().habitat().equals("aquatic"))
                .toList();
        if (pool.isEmpty()) {
            pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid() == null && Expansion.ice(e.species()) == ice)
                    .toList();
        }
        if (pool.isEmpty()) {
            pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid() == null)
                    .toList();
        }
        var chosen = pool.get(level.random.nextInt(pool.size()));
        return new ItemStack(chosen.naturalEgg().get());
    }

    public static int alertNearbyWildDinosaurs(ServerLevel level, BlockPos pos, Player player, double radius) {
        List<Dinosaur> nearby = level.getEntitiesOfClass(
                Dinosaur.class,
                new AABB(pos).inflate(radius),
                d -> d.isAlive() && !d.museum() && d.owner() == null && !d.isBaby() && !Care.asleep(d));
        int count = 0;
        for (Dinosaur dino : nearby) {
            if (player != null && !player.isCreative() && !player.isSpectator()) {
                dino.setTarget(player);
            }
            dino.perform("roar", "threat_display", "call");
            level.sendParticles(ParticleTypes.ANGRY_VILLAGER,
                    dino.getX(), dino.getY() + dino.getBbHeight() + 0.25, dino.getZ(),
                    4, 0.35, 0.25, 0.35, 0.02);
            count++;
        }
        return count;
    }

    // --- Ancient Trap Plate Helper ---

    public static boolean triggerAncientTrap(Level level, BlockPos pos, Entity entity) {
        if (level.isClientSide || !(entity instanceof Player player)) return false;
        if (player.isCreative() || player.isSpectator()) return false;

        long now = level.getGameTime();
        CompoundTag data = player.getPersistentData();
        if (data.contains(TRAP_COOLDOWN_TAG) && now - data.getLong(TRAP_COOLDOWN_TAG) < TRAP_COOLDOWN_TICKS) {
            return false;
        }
        data.putLong(TRAP_COOLDOWN_TAG, now);

        player.hurt(level.damageSources().magic(), 3.0f);
        player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1));
        player.addEffect(new MobEffectInstance(MobEffects.POISON, 60, 0));

        if (level instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.CRIT,
                    pos.getX() + 0.5, pos.getY() + 0.25, pos.getZ() + 0.5,
                    12, 0.3, 0.15, 0.3, 0.08);
            sl.sendParticles(ParticleTypes.SMOKE,
                    pos.getX() + 0.5, pos.getY() + 0.25, pos.getZ() + 0.5,
                    6, 0.2, 0.1, 0.2, 0.02);
            sl.playSound(null, pos, SoundEvents.ARROW_HIT, SoundSource.BLOCKS, 0.9f, 0.8f);
            sl.playSound(null, pos, SoundEvents.TRIPWIRE_CLICK_ON, SoundSource.BLOCKS, 0.8f, 1.1f);
        }
        player.displayClientMessage(Component.translatable("msg.dinoworld.trap_triggered"), true);
        return true;
    }

    // --- Fossil Display Pedestal Helpers ---

    public static boolean isDisplaySpecimen(ItemStack stack) {
        if (stack == null || stack.isEmpty()) return false;
        if (LabStorage.isAnyDna(stack)) return true;
        String path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
        return path.equals("mesozoic_fossil")
                || path.equals("ice_age_fossil")
                || path.equals("ancient_inscribed_stone")
                || path.equals("prehistoric_plant_fossil")
                || path.equals("plant_fossil")
                || path.equals("mesozoic_relic")
                || path.equals("glacial_relic")
                || path.equals("frozen_meat")
                || path.equals("mutagen_dna")
                || path.equals("tyrant_skull_trophy")
                || path.equals("mammoth_tusk_trophy")
                || path.endsWith("_fossil")
                || path.endsWith("_relic")
                || path.endsWith("_dna");
    }

    public static int specimenIndex(ItemStack stack) {
        if (stack == null || stack.isEmpty()) return 0;
        String path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
        return switch (path) {
            case "mesozoic_fossil" -> 1;
            case "ice_age_fossil" -> 2;
            case "ancient_inscribed_stone" -> 3;
            case "prehistoric_plant_fossil", "plant_fossil" -> 4;
            case "mesozoic_relic", "glacial_relic", "tyrant_skull_trophy", "mammoth_tusk_trophy" -> 5;
            default -> 6;
        };
    }

    public static ItemStack getPedestalItem(Level level, BlockPos pos) {
        if (level != null && level.getBlockEntity(pos) instanceof PedestalBlockEntity be) {
            return be.getDisplayedItem();
        }
        return ItemStack.EMPTY;
    }

    public static boolean placeOrTakePedestal(Level level, BlockPos pos, Player player, InteractionHand hand) {
        if (level == null || pos == null || player == null) return false;
        BlockState state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof PedestalBlock)) return false;
        if (!(level.getBlockEntity(pos) instanceof PedestalBlockEntity be)) return false;

        ItemStack current = be.getDisplayedItem();
        ItemStack held = player.getItemInHand(hand);

        if (!current.isEmpty()) {
            if (!level.isClientSide) {
                ItemStack taken = current.copy();
                be.setDisplayedItem(ItemStack.EMPTY);
                level.setBlockAndUpdate(pos, state.setValue(SPECIMEN, 0));
                giveItem(player, taken);
                level.playSound(null, pos, SoundEvents.ITEM_FRAME_REMOVE_ITEM, SoundSource.BLOCKS, 0.8f, 1.0f);
                player.displayClientMessage(Component.translatable("msg.dinoworld.pedestal_removed", taken.getHoverName()), true);
            }
            return true;
        }

        if (!isDisplaySpecimen(held)) {
            if (!level.isClientSide) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.pedestal_invalid"), true);
            }
            return false;
        }

        if (!level.isClientSide) {
            ItemStack placed = held.copyWithCount(1);
            if (!player.getAbilities().instabuild) {
                held.shrink(1);
            }
            be.setDisplayedItem(placed);
            level.setBlockAndUpdate(pos, state.setValue(SPECIMEN, specimenIndex(placed)));
            level.playSound(null, pos, SoundEvents.ITEM_FRAME_ADD_ITEM, SoundSource.BLOCKS, 0.8f, 1.1f);
            if (level instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.END_ROD,
                        pos.getX() + 0.5, pos.getY() + 1.0, pos.getZ() + 0.5,
                        6, 0.15, 0.15, 0.15, 0.01);
            }
            player.displayClientMessage(Component.translatable("msg.dinoworld.pedestal_placed", placed.getHoverName()), true);
        }
        return true;
    }

    // --- Paleontologist Desk Barter Helpers ---

    public static boolean isTradeFossil(ItemStack stack) {
        if (stack == null || stack.isEmpty()) return false;
        String path = BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
        return path.equals("mesozoic_fossil")
                || path.equals("ice_age_fossil")
                || path.equals("ancient_inscribed_stone")
                || path.equals("prehistoric_plant_fossil")
                || path.equals("plant_fossil");
    }

    /**
     * Executes deterministic tiered fossil barter on the provided stack and returns the reward (or EMPTY if < 4 / invalid).
     */
    public static ItemStack barterFossils(Player player, ItemStack offered) {
        if (player == null || !isTradeFossil(offered) || offered.getCount() < 4) {
            return ItemStack.EMPTY;
        }
        int count = offered.getCount();
        int cost = 0;
        ItemStack reward = ItemStack.EMPTY;

        if (count >= 8) {
            Item cryo = Expansion.item("dino_cryo_pod");
            if (cryo != Items.AIR) {
                cost = 8;
                reward = new ItemStack(cryo, 1);
            }
        }
        if (reward.isEmpty() && count >= 6) {
            Item mutagen = Expansion.item("mutagen_dna");
            if (mutagen != Items.AIR) {
                cost = 6;
                reward = new ItemStack(mutagen, 1);
            }
        }
        if (reward.isEmpty() && count >= 4) {
            String path = BuiltInRegistries.ITEM.getKey(offered.getItem()).getPath();
            Item mapItem = Expansion.item("boss_locator_map");
            Item dartItem = Expansion.item("apex_tranq_dart");
            if (path.equals("ancient_inscribed_stone") && mapItem != Items.AIR) {
                cost = 4;
                reward = new ItemStack(mapItem, 1);
            } else if ((path.equals("prehistoric_plant_fossil") || path.equals("plant_fossil")) && dartItem != Items.AIR) {
                cost = 4;
                reward = new ItemStack(dartItem, 4);
            } else {
                int tradeIdx = player.getPersistentData().getInt(DESK_TRADE_COUNT_TAG);
                if (tradeIdx % 2 == 0 && dartItem != Items.AIR) {
                    cost = 4;
                    reward = new ItemStack(dartItem, 4);
                } else if (mapItem != Items.AIR) {
                    cost = 4;
                    reward = new ItemStack(mapItem, 1);
                } else if (dartItem != Items.AIR) {
                    cost = 4;
                    reward = new ItemStack(dartItem, 4);
                }
            }
        }

        if (reward.isEmpty() || cost <= 0) {
            return ItemStack.EMPTY;
        }
        if (!player.getAbilities().instabuild) {
            offered.shrink(cost);
        }
        int nextTrade = player.getPersistentData().getInt(DESK_TRADE_COUNT_TAG) + 1;
        player.getPersistentData().putInt(DESK_TRADE_COUNT_TAG, nextTrade);
        return reward;
    }

    private static void showDeskGuide(Player player) {
        player.displayClientMessage(Component.translatable("msg.dinoworld.desk_guide_header"), false);
        player.displayClientMessage(Component.translatable("msg.dinoworld.desk_guide_t1"), false);
        player.displayClientMessage(Component.translatable("msg.dinoworld.desk_guide_t2"), false);
        player.displayClientMessage(Component.translatable("msg.dinoworld.desk_guide_t3"), false);
    }

    // --- Daily Research Contracts at Paleontologist Desk (B1) ---

    public static long currentResearchDay(ServerLevel level) {
        return level == null ? 0L : Math.max(0L, level.getDayTime() / 24_000L);
    }

    public static boolean hasCompletedDailyContract(ServerLevel level, Player player) {
        if (level == null || player == null) return false;
        CompoundTag saved = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
        return saved.contains(TAG_CONTRACT_DONE_DAY) && saved.getLong(TAG_CONTRACT_DONE_DAY) == currentResearchDay(level);
    }

    public static DinoRegistry.Entry getDailyContractSpecies(ServerLevel level, Player player) {
        List<DinoRegistry.Entry> natural = DinoRegistry.ENTRIES.stream()
                .filter(e -> e.species().hybrid() == null)
                .toList();
        long day = currentResearchDay(level);
        int rerollOffset = 0;
        if (player != null) {
            CompoundTag saved = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
            if (saved.contains(TAG_CONTRACT_REROLL_DAY) && saved.getLong(TAG_CONTRACT_REROLL_DAY) == day) {
                rerollOffset = saved.getInt(TAG_CONTRACT_REROLL_OFFSET);
            }
        }
        long uuidBits = player == null ? 0L : (player.getUUID().getMostSignificantBits() ^ player.getUUID().getLeastSignificantBits());
        long seed = day * 6364136223846793005L ^ uuidBits ^ (rerollOffset * 1442695040888963407L);
        int idx = Math.floorMod(Long.hashCode(seed), natural.size());
        return natural.get(idx);
    }

    public static boolean rerollDailyContract(ServerLevel level, Player player) {
        if (level == null || player == null) return false;
        long day = currentResearchDay(level);
        if (hasCompletedDailyContract(level, player)) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.contract.already_done"), true);
            return false;
        }
        CompoundTag root = player.getPersistentData();
        CompoundTag saved = root.getCompound(Player.PERSISTED_NBT_TAG);
        if (saved.contains(TAG_CONTRACT_REROLL_DAY) && saved.getLong(TAG_CONTRACT_REROLL_DAY) == day) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.contract.reroll_used"), true);
            return false;
        }
        saved.putLong(TAG_CONTRACT_REROLL_DAY, day);
        saved.putInt(TAG_CONTRACT_REROLL_OFFSET, saved.getInt(TAG_CONTRACT_REROLL_OFFSET) + 1);
        root.put(Player.PERSISTED_NBT_TAG, saved);
        DinoRegistry.Entry next = getDailyContractSpecies(level, player);
        player.displayClientMessage(Component.translatable("msg.dinoworld.contract.rerolled",
                Component.translatable(next.type().get().getDescriptionId())), true);
        return true;
    }

    public static boolean submitDailyContract(ServerLevel level, Player player, ItemStack offered) {
        if (level == null || player == null || offered == null || offered.isEmpty()) return false;
        if (hasCompletedDailyContract(level, player)) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.contract.already_done"), true);
            return false;
        }
        DinoRegistry.Entry target = getDailyContractSpecies(level, player);
        if (!offered.is(target.dna().get())) return false;

        long day = currentResearchDay(level);
        CompoundTag root = player.getPersistentData();
        CompoundTag saved = root.getCompound(Player.PERSISTED_NBT_TAG);
        boolean liveBonus = saved.contains("dw_live_sampled_" + target.species().id())
                && saved.getLong("dw_live_sampled_" + target.species().id()) == day;

        int streak = saved.contains(TAG_CONTRACT_DONE_DAY) && saved.getLong(TAG_CONTRACT_DONE_DAY) == day - 1
                ? saved.getInt(TAG_CONTRACT_STREAK) + 1
                : 1;
        saved.putLong(TAG_CONTRACT_DONE_DAY, day);
        saved.putInt(TAG_CONTRACT_STREAK, streak);
        root.put(Player.PERSISTED_NBT_TAG, saved);

        if (!player.getAbilities().instabuild) {
            offered.shrink(1);
        }

        int mutagenCount = 3 + Math.min(3, streak / 2) + (liveBonus ? 2 : 0);
        Item mutagen = Expansion.item("mutagen_dna");
        if (mutagen != Items.AIR) giveItem(player, new ItemStack(mutagen, mutagenCount));
        giveItem(player, new ItemStack(Items.EMERALD, 4 + Math.min(4, streak)));
        if (streak % 3 == 0) {
            Item cryo = Expansion.item("dino_cryo_pod");
            if (cryo != Items.AIR) giveItem(player, new ItemStack(cryo, 1));
        } else {
            Item frag = Expansion.item("ancient_map_fragment");
            if (frag != Items.AIR) giveItem(player, new ItemStack(frag, 1));
        }
        if (liveBonus) {
            Item medkit = Expansion.item("dino_medkit");
            if (medkit != Items.AIR) giveItem(player, new ItemStack(medkit, 1));
        }
        player.giveExperiencePoints(liveBonus ? 170 : 120);

        player.displayClientMessage(Component.translatable(
                liveBonus ? "msg.dinoworld.contract.completed_live" : "msg.dinoworld.contract.completed",
                Component.translatable(target.type().get().getDescriptionId()), streak, mutagenCount), false);
        return true;
    }

    private static void showContractStatus(ServerLevel level, Player player) {
        if (hasCompletedDailyContract(level, player)) {
            int streak = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG).getInt(TAG_CONTRACT_STREAK);
            player.displayClientMessage(Component.translatable("msg.dinoworld.contract.status_done", streak), false);
            return;
        }
        DinoRegistry.Entry target = getDailyContractSpecies(level, player);
        int streak = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG).getInt(TAG_CONTRACT_STREAK);
        player.displayClientMessage(Component.translatable("msg.dinoworld.contract.status_active",
                Component.translatable(target.type().get().getDescriptionId()), streak), false);
        player.displayClientMessage(Component.translatable("msg.dinoworld.contract.hint"), false);
    }

    private static void giveItem(Player player, ItemStack stack) {
        if (stack.isEmpty()) return;
        if (!player.addItem(stack)) {
            player.drop(stack, false);
        }
    }

    // --- Block Implementations ---

    private static final class WildDinoNestBlock extends Block {
        private static final VoxelShape SHAPE = Block.box(1, 0, 1, 15, 6, 15);

        WildDinoNestBlock(Properties props) {
            super(props);
            registerDefaultState(defaultBlockState().setValue(HARVESTED, false));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(HARVESTED);
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return SHAPE;
        }

        @Override
        protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
            if (state.getValue(HARVESTED) && random.nextInt(5) == 0) {
                level.setBlockAndUpdate(pos, state.setValue(HARVESTED, false));
            }
        }

        @Override
        protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
            if (state.getValue(HARVESTED)) {
                if (!level.isClientSide) {
                    player.displayClientMessage(Component.translatable("msg.dinoworld.nest_empty"), true);
                }
                return InteractionResult.FAIL;
            }
            if (level instanceof ServerLevel sl) {
                ItemStack egg = rollNestEgg(sl, pos);
                giveItem(player, egg.copy());
                sl.setBlockAndUpdate(pos, state.setValue(HARVESTED, true));
                sl.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.8f, 1.1f);

                int alerted = alertNearbyWildDinosaurs(sl, pos, player, 24.0);
                if (alerted > 0) {
                    sl.playSound(null, pos, SoundEvents.RAVAGER_ROAR, SoundSource.HOSTILE, 0.9f, 0.95f);
                    player.displayClientMessage(Component.translatable("msg.dinoworld.nest_alert", alerted), true);
                } else {
                    player.displayClientMessage(Component.translatable("msg.dinoworld.nest_harvested", egg.getHoverName()), true);
                }
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    private static final class AncientTrapPlateBlock extends Block {
        private static final VoxelShape SHAPE = Block.box(1, 0, 1, 15, 2, 15);

        AncientTrapPlateBlock(Properties props) {
            super(props);
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return SHAPE;
        }

        @Override
        public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {
            triggerAncientTrap(level, pos, entity);
            super.stepOn(level, pos, state, entity);
        }

        @Override
        protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
            triggerAncientTrap(level, pos, entity);
        }
    }

    private static final class TrophyBlock extends Block implements EntityBlock {
        private static final VoxelShape TYRANT_SHAPE = Shapes.or(
                Block.box(2, 0, 2, 14, 4, 14),
                Block.box(4, 4, 3, 12, 13, 13)
        );
        private static final VoxelShape MAMMOTH_SHAPE = Shapes.or(
                Block.box(2, 0, 2, 14, 4, 14),
                Block.box(3, 4, 4, 13, 14, 12)
        );
        private final boolean mammoth;

        TrophyBlock(boolean mammoth, Properties props) {
            super(props);
            this.mammoth = mammoth;
            registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext ctx) {
            return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
        }

        @Override
        protected BlockState rotate(BlockState state, Rotation rot) {
            return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
        }

        @Override
        protected BlockState mirror(BlockState state, Mirror mirror) {
            return rotate(state, mirror.getRotation(state.getValue(FACING)));
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return mammoth ? MAMMOTH_SHAPE : TYRANT_SHAPE;
        }

        @Override
        public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
            return new TrophyBlockEntity(pos, state);
        }

        @Override
        public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
            return !level.isClientSide && type == TROPHY_BE.get()
                    ? (l, p, s, be) -> TrophyBlockEntity.tick((ServerLevel) l, p)
                    : null;
        }

        @Override
        protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
            if (!level.isClientSide) {
                player.displayClientMessage(Component.translatable(
                        mammoth ? "msg.dinoworld.trophy_mammoth_aura" : "msg.dinoworld.trophy_tyrant_aura",
                        DEFAULT_TROPHY_AURA_RADIUS), true);
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    private static final class PedestalBlock extends Block implements EntityBlock {
        private static final VoxelShape SHAPE = Shapes.or(
                Block.box(2, 0, 2, 14, 3, 14),
                Block.box(4, 3, 4, 12, 11, 12),
                Block.box(2, 11, 2, 14, 14, 14)
        );

        PedestalBlock(Properties props) {
            super(props);
            registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(SPECIMEN, 0));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING, SPECIMEN);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext ctx) {
            return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
        }

        @Override
        protected BlockState rotate(BlockState state, Rotation rot) {
            return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
        }

        @Override
        protected BlockState mirror(BlockState state, Mirror mirror) {
            return rotate(state, mirror.getRotation(state.getValue(FACING)));
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return SHAPE;
        }

        @Override
        public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
            return new PedestalBlockEntity(pos, state);
        }

        @Override
        protected void onRemove(BlockState oldState, Level level, BlockPos pos, BlockState newState, boolean moved) {
            if (oldState.getBlock() != newState.getBlock() && level.getBlockEntity(pos) instanceof PedestalBlockEntity be) {
                ItemStack stored = be.getDisplayedItem();
                if (!stored.isEmpty()) {
                    Containers.dropItemStack(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, stored);
                    be.setDisplayedItem(ItemStack.EMPTY);
                }
            }
            super.onRemove(oldState, level, pos, newState, moved);
        }

        @Override
        protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
            placeOrTakePedestal(level, pos, player, InteractionHand.MAIN_HAND);
            return InteractionResult.sidedSuccess(level.isClientSide);
        }

        @Override
        protected ItemInteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
            if (held.isEmpty()) {
                return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
            }
            placeOrTakePedestal(level, pos, player, hand);
            return ItemInteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    private static final class PaleontologistDeskBlock extends Block {
        private static final VoxelShape SHAPE = Shapes.or(
                Block.box(0, 11, 0, 16, 15, 16),
                Block.box(1, 0, 1, 4, 11, 4),
                Block.box(12, 0, 1, 15, 11, 4),
                Block.box(1, 0, 12, 4, 11, 15),
                Block.box(12, 0, 12, 15, 11, 15)
        );

        PaleontologistDeskBlock(Properties props) {
            super(props);
            registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext ctx) {
            return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
        }

        @Override
        protected BlockState rotate(BlockState state, Rotation rot) {
            return state.setValue(FACING, rot.rotate(state.getValue(FACING)));
        }

        @Override
        protected BlockState mirror(BlockState state, Mirror mirror) {
            return rotate(state, mirror.getRotation(state.getValue(FACING)));
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext ctx) {
            return SHAPE;
        }

        @Override
        protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
            if (level instanceof ServerLevel sl) {
                if (player.isShiftKeyDown()) {
                    if (rerollDailyContract(sl, player)) {
                        sl.playSound(null, pos, SoundEvents.BOOK_PAGE_TURN, SoundSource.BLOCKS, 0.9f, 1.15f);
                    }
                } else {
                    showContractStatus(sl, player);
                    showDeskGuide(player);
                }
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }

        @Override
        protected ItemInteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
            if (held.isEmpty()) {
                return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
            }
            if (LabStorage.isAnyDna(held)) {
                if (level instanceof ServerLevel sl) {
                    if (submitDailyContract(sl, player, held)) {
                        sl.playSound(null, pos, SoundEvents.UI_TOAST_CHALLENGE_COMPLETE, SoundSource.BLOCKS, 0.9f, 1.1f);
                        sl.sendParticles(ParticleTypes.HAPPY_VILLAGER,
                                pos.getX() + 0.5, pos.getY() + 1.05, pos.getZ() + 0.5,
                                12, 0.35, 0.25, 0.35, 0.03);
                    } else if (!hasCompletedDailyContract(sl, player)) {
                        DinoRegistry.Entry target = getDailyContractSpecies(sl, player);
                        player.displayClientMessage(Component.translatable("msg.dinoworld.contract.wrong_dna",
                                Component.translatable(target.type().get().getDescriptionId())), true);
                    }
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            if (!isTradeFossil(held)) {
                if (level instanceof ServerLevel sl) {
                    showContractStatus(sl, player);
                    showDeskGuide(player);
                }
                return ItemInteractionResult.sidedSuccess(level.isClientSide);
            }
            if (level instanceof ServerLevel sl) {
                if (held.getCount() < 4) {
                    player.displayClientMessage(Component.translatable("msg.dinoworld.desk_need_four"), true);
                    return ItemInteractionResult.sidedSuccess(false);
                }
                ItemStack reward = barterFossils(player, held);
                if (reward.isEmpty()) {
                    player.displayClientMessage(Component.translatable("msg.dinoworld.desk_trade_unavailable"), true);
                    return ItemInteractionResult.sidedSuccess(false);
                }
                giveItem(player, reward.copy());
                sl.playSound(null, pos, SoundEvents.VILLAGER_TRADE, SoundSource.BLOCKS, 0.9f, 1.05f);
                sl.sendParticles(ParticleTypes.HAPPY_VILLAGER,
                        pos.getX() + 0.5, pos.getY() + 1.05, pos.getZ() + 0.5,
                        8, 0.3, 0.2, 0.3, 0.02);
                player.displayClientMessage(Component.translatable("msg.dinoworld.desk_traded", reward.getHoverName(), reward.getCount()), true);
            }
            return ItemInteractionResult.sidedSuccess(level.isClientSide);
        }
    }

    // --- Self-Contained BlockEntities ---

    public static final class TrophyBlockEntity extends BlockEntity {
        public TrophyBlockEntity(BlockPos pos, BlockState state) {
            super(TROPHY_BE.get(), pos, state);
        }

        static void tick(ServerLevel level, BlockPos pos) {
            if (level.getGameTime() % 80L != 0L) return;
            applyTrophyAuraTick(level, pos, DEFAULT_TROPHY_AURA_RADIUS);
        }
    }

    public static final class PedestalBlockEntity extends BlockEntity {
        private ItemStack displayedItem = ItemStack.EMPTY;

        public PedestalBlockEntity(BlockPos pos, BlockState state) {
            super(PEDESTAL_BE.get(), pos, state);
        }

        public ItemStack getDisplayedItem() {
            return displayedItem;
        }

        public void setDisplayedItem(ItemStack stack) {
            this.displayedItem = stack == null ? ItemStack.EMPTY : stack;
            setChanged();
            if (level != null && !level.isClientSide) {
                level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
            }
        }

        @Override
        protected void saveAdditional(CompoundTag tag, HolderLookup.Provider regs) {
            super.saveAdditional(tag, regs);
            if (!displayedItem.isEmpty()) {
                tag.put("DisplayedItem", displayedItem.save(regs));
            }
        }

        @Override
        protected void loadAdditional(CompoundTag tag, HolderLookup.Provider regs) {
            super.loadAdditional(tag, regs);
            displayedItem = tag.contains("DisplayedItem")
                    ? ItemStack.parseOptional(regs, tag.getCompound("DisplayedItem"))
                    : ItemStack.EMPTY;
        }

        @Override
        public CompoundTag getUpdateTag(HolderLookup.Provider regs) {
            CompoundTag tag = new CompoundTag();
            saveAdditional(tag, regs);
            return tag;
        }

        @Override
        public ClientboundBlockEntityDataPacket getUpdatePacket() {
            return ClientboundBlockEntityDataPacket.create(this);
        }
    }
}
