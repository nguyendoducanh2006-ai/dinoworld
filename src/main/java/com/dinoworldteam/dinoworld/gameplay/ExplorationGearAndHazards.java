package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.PickaxeItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.AbstractFurnaceBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CampfireBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.entity.EntityTypeTest;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingKnockBackEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Exploration gear (Cryo Pod, Tracker Collar, Archaeology Brush, Fossil Pickaxe,
 * Dino-Hide & Mammoth-Fur armor sets) and Era environmental hazards
 * (Mesozoic volcanic micro-meteor showers and Ice Age extreme blizzards).
 */
public final class ExplorationGearAndHazards {
    private static final String TAG_POD_ENTITY = "dw_pod_entity";
    private static final String TAG_POD_SPECIES = "dw_pod_species";
    private static final String TAG_POD_NAME = "dw_pod_name";
    private static final String TAG_POD_GROWTH = "dw_pod_growth";
    private static final String TAG_TRACKED = "dw_tracked";
    private static final String TAG_TRACKED_OWNER = "dw_tracked_owner";
    private static final String TAG_TRACKED_UUID = "dw_tracked_uuid";
    private static final String TAG_TRACKED_NAME = "dw_tracked_name";
    private static final String TAG_NEXT_METEOR_TICK = "dw_next_meteor_tick";

    private static final Set<String> HANDLED_ITEMS = Set.of(
            "dino_cryo_pod",
            "dino_tracker_collar",
            "archaeology_brush",
            "fossil_pickaxe",
            "dino_hide_helmet",
            "dino_hide_chestplate",
            "dino_hide_leggings",
            "dino_hide_boots",
            "mammoth_fur_helmet",
            "mammoth_fur_chestplate",
            "mammoth_fur_leggings",
            "mammoth_fur_boots"
    );

    public static volatile boolean forceBonusDropForTest = false;

    public static final DeferredRegister<ArmorMaterial> ARMOR_MATERIALS =
            DeferredRegister.create(Registries.ARMOR_MATERIAL, DinoWorld.ID);

    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> DINO_HIDE_ARMOR =
            ARMOR_MATERIALS.register("dino_hide", () -> new ArmorMaterial(
                    armorDefense(3, 5, 7, 3, 6),
                    15,
                    SoundEvents.ARMOR_EQUIP_LEATHER,
                    () -> Ingredient.of(Items.LEATHER),
                    List.of(new ArmorMaterial.Layer(DinoWorld.id("dino_hide"))),
                    1.5f,
                    0.05f
            ));

    public static final DeferredHolder<ArmorMaterial, ArmorMaterial> MAMMOTH_FUR_ARMOR =
            ARMOR_MATERIALS.register("mammoth_fur", () -> new ArmorMaterial(
                    armorDefense(3, 6, 7, 3, 7),
                    14,
                    SoundEvents.ARMOR_EQUIP_LEATHER,
                    () -> Ingredient.of(Items.LEATHER),
                    List.of(new ArmorMaterial.Layer(DinoWorld.id("mammoth_fur"))),
                    2.0f,
                    0.10f
            ));

    private static final Tier FOSSIL_PICKAXE_TIER = new Tier() {
        @Override public int getUses() { return 950; }
        @Override public float getSpeed() { return 7.5f; }
        @Override public float getAttackDamageBonus() { return 2.5f; }
        @Override public TagKey<Block> getIncorrectBlocksForDrops() { return BlockTags.INCORRECT_FOR_DIAMOND_TOOL; }
        @Override public int getEnchantmentValue() { return 16; }
        @Override public Ingredient getRepairIngredient() { return Ingredient.of(Items.DIAMOND); }
    };

    private ExplorationGearAndHazards() {}

    private static EnumMap<ArmorItem.Type, Integer> armorDefense(int boots, int legs, int chest, int helm, int body) {
        EnumMap<ArmorItem.Type, Integer> map = new EnumMap<>(ArmorItem.Type.class);
        map.put(ArmorItem.Type.BOOTS, boots);
        map.put(ArmorItem.Type.LEGGINGS, legs);
        map.put(ArmorItem.Type.CHESTPLATE, chest);
        map.put(ArmorItem.Type.HELMET, helm);
        map.put(ArmorItem.Type.BODY, body);
        return map;
    }

    public static boolean handlesItem(String name) {
        return name != null && HANDLED_ITEMS.contains(name);
    }

    public static Item makeItem(String name) {
        return switch (name) {
            case "dino_cryo_pod" -> new CryoPodItem();
            case "dino_tracker_collar" -> new TrackerCollarItem();
            case "archaeology_brush" -> new ArchaeologyBrushItem();
            case "fossil_pickaxe" -> new FossilPickaxeItem();
            case "dino_hide_helmet" -> new DinoHideArmorItem(ArmorItem.Type.HELMET);
            case "dino_hide_chestplate" -> new DinoHideArmorItem(ArmorItem.Type.CHESTPLATE);
            case "dino_hide_leggings" -> new DinoHideArmorItem(ArmorItem.Type.LEGGINGS);
            case "dino_hide_boots" -> new DinoHideArmorItem(ArmorItem.Type.BOOTS);
            case "mammoth_fur_helmet" -> new MammothFurArmorItem(ArmorItem.Type.HELMET);
            case "mammoth_fur_chestplate" -> new MammothFurArmorItem(ArmorItem.Type.CHESTPLATE);
            case "mammoth_fur_leggings" -> new MammothFurArmorItem(ArmorItem.Type.LEGGINGS);
            case "mammoth_fur_boots" -> new MammothFurArmorItem(ArmorItem.Type.BOOTS);
            default -> throw new IllegalArgumentException("Unhandled exploration gear item: " + name);
        };
    }

    public static void register(IEventBus bus) {
        ARMOR_MATERIALS.register(bus);
        NeoForge.EVENT_BUS.addListener(ExplorationGearAndHazards::onPlayerTick);
        NeoForge.EVENT_BUS.addListener(ExplorationGearAndHazards::onLivingIncomingDamage);
        NeoForge.EVENT_BUS.addListener(ExplorationGearAndHazards::onLivingKnockBack);
        NeoForge.EVENT_BUS.addListener(ExplorationGearAndHazards::onBlockBreak);
    }

    // -------------------------------------------------------------------------
    // Public Static Helpers (used by gameplay & GameTests)
    // -------------------------------------------------------------------------

    public static boolean hasStoredEntity(ItemStack stack) {
        if (stack == null || stack.isEmpty()) return false;
        CompoundTag tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        return tag.contains(TAG_POD_ENTITY, Tag.TAG_COMPOUND);
    }

    public static boolean captureEntity(ItemStack stack, Player player, Dinosaur dino) {
        if (stack == null || stack.isEmpty() || player == null || dino == null) return false;
        if (!dino.isAlive() || dino.museum() || hasStoredEntity(stack)) return false;
        if (dino.owner() == null || !dino.owner().equals(player.getUUID())) return false;

        dino.ejectPassengers();
        dino.stopRiding();

        CompoundTag entityTag = new CompoundTag();
        if (!dino.save(entityTag)) return false;
        entityTag.remove("Pos");
        entityTag.remove("Motion");
        entityTag.remove("Dimension");
        entityTag.remove("PortalCooldown");

        String speciesId = dino.species().id();
        String displayName = dino.getName().getString();
        int growth = dino.growth();
        boolean female = dino.female();

        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> {
            tag.put(TAG_POD_ENTITY, entityTag);
            tag.putString(TAG_POD_SPECIES, speciesId);
            tag.putString(TAG_POD_NAME, displayName);
            tag.putInt(TAG_POD_GROWTH, growth);
            tag.putBoolean("dw_pod_female", female);
        });

        if (dino.level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.END_ROD, dino.getX(), dino.getY() + dino.getBbHeight() * 0.5, dino.getZ(),
                    16, 0.35, 0.35, 0.35, 0.04);
            sl.playSound(null, dino.blockPosition(), SoundEvents.BEACON_POWER_SELECT, SoundSource.PLAYERS, 0.9f, 1.35f);
        }
        dino.discard();
        return true;
    }

    public static Dinosaur releaseEntity(ItemStack stack, ServerLevel level, BlockPos spawnPos) {
        if (stack == null || stack.isEmpty() || level == null || spawnPos == null || !hasStoredEntity(stack)) {
            return null;
        }
        CompoundTag customTag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        CompoundTag entityTag = customTag.getCompound(TAG_POD_ENTITY).copy();
        if (entityTag.hasUUID("UUID") && level.getEntity(entityTag.getUUID("UUID")) != null) {
            entityTag.putUUID("UUID", UUID.randomUUID());
        }

        Optional<Entity> created = EntityType.create(entityTag, level);
        if (created.isEmpty() || !(created.get() instanceof Dinosaur dino)) {
            return null;
        }

        dino.moveTo(spawnPos.getX() + 0.5, spawnPos.getY(), spawnPos.getZ() + 0.5, level.random.nextFloat() * 360.0f, 0.0f);
        dino.setDeltaMovement(Vec3.ZERO);
        dino.fallDistance = 0.0f;
        if (!level.addFreshEntity(dino)) {
            return null;
        }

        CustomData.update(DataComponents.CUSTOM_DATA, stack, tag -> {
            tag.remove(TAG_POD_ENTITY);
            tag.remove(TAG_POD_SPECIES);
            tag.remove(TAG_POD_NAME);
            tag.remove(TAG_POD_GROWTH);
            tag.remove("dw_pod_female");
        });
        if (stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).isEmpty()) {
            stack.remove(DataComponents.CUSTOM_DATA);
        }

        level.sendParticles(ParticleTypes.HAPPY_VILLAGER, dino.getX(), dino.getY() + 0.6, dino.getZ(),
                12, 0.35, 0.35, 0.35, 0.04);
        level.playSound(null, spawnPos, SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS, 0.9f, 1.15f);
        return dino;
    }

    public static boolean isTrackedDino(Dinosaur dino) {
        return dino != null && dino.getPersistentData().getBoolean(TAG_TRACKED);
    }

    public static boolean tagTrackedDino(ItemStack collarStack, Player player, Dinosaur dino) {
        if (collarStack == null || collarStack.isEmpty() || player == null || dino == null) return false;
        if (!dino.isAlive() || dino.museum()) return false;
        if (dino.owner() == null || !dino.owner().equals(player.getUUID())) return false;

        dino.getPersistentData().putBoolean(TAG_TRACKED, true);
        dino.getPersistentData().putUUID(TAG_TRACKED_OWNER, player.getUUID());
        CustomData.update(DataComponents.CUSTOM_DATA, collarStack, tag -> {
            tag.putUUID(TAG_TRACKED_UUID, dino.getUUID());
            tag.putString(TAG_TRACKED_NAME, dino.getName().getString());
        });

        if (dino.level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.GLOW, dino.getX(), dino.getY() + dino.getBbHeight() * 0.7, dino.getZ(),
                    10, 0.3, 0.3, 0.3, 0.02);
            sl.playSound(null, dino.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 0.85f, 1.3f);
        }
        return true;
    }

    public static List<Dinosaur> locateTrackedDinos(ServerLevel level, ServerPlayer player) {
        if (level == null || player == null) return List.of();
        UUID ownerId = player.getUUID();
        List<Dinosaur> found = new ArrayList<>();
        Set<UUID> seen = new HashSet<>();

        for (Dinosaur d : level.getEntities(EntityTypeTest.forClass(Dinosaur.class),
                d -> d.isAlive() && !d.museum() && ownerId.equals(d.owner()) && isTrackedDino(d))) {
            if (seen.add(d.getUUID())) {
                found.add(d);
            }
        }

        found.sort(Comparator.comparingDouble(d -> d.distanceToSqr(player)));
        for (Dinosaur d : found) {
            d.addEffect(new MobEffectInstance(MobEffects.GLOWING, 120, 0, false, false));
            int dist = Math.max(0, (int) Math.round(Math.sqrt(d.distanceToSqr(player))));
            player.sendSystemMessage(Component.translatableWithFallback(
                    "msg.dinoworld.tracker.ping_line",
                    "Tracked %s at (%d, %d, %d) — %dm away",
                    d.getName(), d.getBlockX(), d.getBlockY(), d.getBlockZ(), dist));
        }
        return found;
    }

    public static boolean isFossilOre(BlockState state) {
        if (state == null) return false;
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(state.getBlock());
        if (!DinoWorld.ID.equals(id.getNamespace())) return false;
        String path = id.getPath();
        return path.endsWith("mesozoic_fossil_ore") || path.endsWith("ice_age_fossil_ore");
    }

    public static boolean isBrushableSoil(BlockState state) {
        if (state == null) return false;
        if (state.is(BlockTags.SAND)
                || state.is(Blocks.GRAVEL)
                || state.is(Blocks.SUSPICIOUS_GRAVEL)
                || state.is(Blocks.COARSE_DIRT)
                || state.is(Blocks.ROOTED_DIRT)
                || state.is(Blocks.MUD)) {
            return true;
        }
        ResourceLocation id = BuiltInRegistries.BLOCK.getKey(state.getBlock());
        return DinoWorld.ID.equals(id.getNamespace()) && Set.of("prehistoric_mud", "permafrost_dirt", "volcanic_ash").contains(id.getPath());
    }

    public static ItemStack rollBonusFossilDrop(RandomSource random, boolean iceAge) {
        int roll = random.nextInt(100);
        if (roll < 22) {
            var pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid() == null && Expansion.ice(e.species()) == iceAge)
                    .toList();
            if (!pool.isEmpty()) {
                return new ItemStack(pool.get(random.nextInt(pool.size())).dna().get());
            }
        }
        String itemId;
        if (iceAge) {
            if (roll < 52) itemId = "ice_age_fossil";
            else if (roll < 74) itemId = "glacial_relic";
            else if (roll < 88) itemId = "mutagen_dna";
            else if (roll < 95) itemId = "frozen_meat";
            else itemId = "ancient_inscribed_stone";
        } else {
            if (roll < 52) itemId = "mesozoic_fossil";
            else if (roll < 74) itemId = "mesozoic_relic";
            else if (roll < 88) itemId = "mutagen_dna";
            else if (roll < 95) itemId = "prehistoric_plant_fossil";
            else itemId = "ancient_inscribed_stone";
        }
        Item item = Expansion.item(itemId);
        return item == Items.AIR ? new ItemStack(Items.BONE) : new ItemStack(item);
    }

    public static ItemStack brushBlock(ItemStack brushStack, ServerLevel level, ServerPlayer player, BlockPos pos) {
        if (level == null || player == null || pos == null) return ItemStack.EMPTY;
        BlockState state = level.getBlockState(pos);
        if (!isBrushableSoil(state)) return ItemStack.EMPTY;

        if (!brushStack.isEmpty()) {
            player.getCooldowns().addCooldown(brushStack.getItem(), 30);
            brushStack.hurtAndBreak(1, level, player, item -> {});
        }

        level.playSound(null, pos, state.is(BlockTags.SAND) ? SoundEvents.BRUSH_SAND : SoundEvents.BRUSH_GRAVEL,
                SoundSource.PLAYERS, 0.9f, 1.0f);
        level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, state),
                pos.getX() + 0.5, pos.getY() + 1.0, pos.getZ() + 0.5,
                8, 0.25, 0.1, 0.25, 0.04);

        if (!forceBonusDropForTest && level.random.nextDouble() >= 0.35) {
            return ItemStack.EMPTY;
        }

        boolean cold = level.dimension().location().equals(DinoWorld.id("ice_age_era"))
                || level.getBiome(pos).value().coldEnoughToSnow(pos);
        ItemStack drop = rollBrushSoilDrop(level.random, cold);
        spawnDrop(level, pos.getX() + 0.5, pos.getY() + 1.05, pos.getZ() + 0.5, drop);
        return drop;
    }

    private static ItemStack rollBrushSoilDrop(RandomSource random, boolean cold) {
        int roll = random.nextInt(100);
        if (roll < 25) return new ItemStack(Items.BONE);
        if (roll < 45) return new ItemStack(Items.BONE_MEAL, 1 + random.nextInt(2));
        if (roll < 68) return new ItemStack(Expansion.item(cold ? "ice_age_fossil" : "mesozoic_fossil"));
        if (roll < 82) return new ItemStack(Expansion.item("prehistoric_plant_fossil"));
        if (roll < 92) return new ItemStack(Expansion.item("ancient_map_fragment"));
        return new ItemStack(Expansion.item(cold ? "glacial_relic" : "mesozoic_relic"));
    }

    public static int countDinoHidePieces(Player player) {
        if (player == null) return 0;
        int count = 0;
        for (EquipmentSlot slot : List.of(EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET)) {
            if (player.getItemBySlot(slot).getItem() instanceof DinoHideArmorItem) count++;
        }
        return count;
    }

    public static int countMammothFurPieces(Player player) {
        if (player == null) return 0;
        int count = 0;
        for (EquipmentSlot slot : List.of(EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET)) {
            if (player.getItemBySlot(slot).getItem() instanceof MammothFurArmorItem) count++;
        }
        return count;
    }

    public static boolean isProtectedFromBlizzard(Player player) {
        return countMammothFurPieces(player) >= 2;
    }

    public static boolean hasNearbyHeatSource(Level level, BlockPos center, int radius) {
        if (level == null || center == null) return false;
        BlockPos min = center.offset(-radius, -radius, -radius);
        BlockPos max = center.offset(radius, radius, radius);
        for (BlockPos p : BlockPos.betweenClosed(min, max)) {
            BlockState st = level.getBlockState(p);
            if (isHeatBlock(st)) return true;
        }
        return false;
    }

    private static boolean isHeatBlock(BlockState st) {
        if (st.getFluidState().is(FluidTags.LAVA)) return true;
        if (CampfireBlock.isLitCampfire(st)) return true;
        if (st.getBlock() instanceof AbstractFurnaceBlock && st.hasProperty(AbstractFurnaceBlock.LIT) && st.getValue(AbstractFurnaceBlock.LIT)) {
            return true;
        }
        return st.is(Blocks.TORCH)
                || st.is(Blocks.WALL_TORCH)
                || st.is(Blocks.SOUL_TORCH)
                || st.is(Blocks.SOUL_WALL_TORCH)
                || st.is(Blocks.FIRE)
                || st.is(Blocks.SOUL_FIRE)
                || st.is(Blocks.LAVA)
                || st.is(Blocks.MAGMA_BLOCK);
    }

    public static BlockPos triggerDinosaurEraHazard(ServerLevel level, ServerPlayer player, BlockPos nearPos) {
        if (level == null || nearPos == null) return nearPos;
        BlockPos impact = resolveMeteorLandingPos(level, nearPos);

        if (player != null) {
            player.displayClientMessage(Component.translatableWithFallback(
                    "msg.dinoworld.hazard.meteor_warning",
                    "Volcanic Micro-Meteor Shower incoming nearby!"), true);
        }

        for (int dy = 12; dy >= 1; dy--) {
            double py = impact.getY() + dy;
            level.sendParticles(ParticleTypes.FLAME, impact.getX() + 0.5, py, impact.getZ() + 0.5,
                    4, 0.2, 0.2, 0.2, 0.02);
            level.sendParticles(ParticleTypes.ASH, impact.getX() + 0.5, py, impact.getZ() + 0.5,
                    5, 0.35, 0.25, 0.35, 0.01);
        }
        level.sendParticles(ParticleTypes.LAVA, impact.getX() + 0.5, impact.getY() + 0.8, impact.getZ() + 0.5,
                10, 0.4, 0.3, 0.4, 0.05);
        level.playSound(null, impact, SoundEvents.FIRECHARGE_USE, SoundSource.AMBIENT, 1.0f, 0.75f);

        Block meteorite = BuiltInRegistries.BLOCK.get(DinoWorld.id("meteorite_rock"));
        if (meteorite != Blocks.AIR) {
            level.setBlockAndUpdate(impact, meteorite.defaultBlockState());
        }

        Item mutagen = Expansion.item("mutagen_dna");
        if (mutagen != Items.AIR) {
            int count = 1 + level.random.nextInt(3);
            spawnDrop(level, impact.getX() + 0.5, impact.getY() + 1.15, impact.getZ() + 0.5, new ItemStack(mutagen, count));
        }
        return impact;
    }

    private static BlockPos resolveMeteorLandingPos(ServerLevel level, BlockPos target) {
        BlockState at = level.getBlockState(target);
        if (!at.canBeReplaced() && at.getDestroySpeed(level, target) >= 0) {
            BlockPos above = target.above();
            if (!level.isOutsideBuildHeight(above) && level.getBlockState(above).canBeReplaced()) {
                return above;
            }
        }
        BlockPos cursor = target;
        for (int i = 0; i < 16; i++) {
            BlockPos below = cursor.below();
            if (level.isOutsideBuildHeight(below)) break;
            if (!level.getBlockState(below).canBeReplaced()) break;
            cursor = below;
        }
        return cursor;
    }

    public static boolean applyIceAgeBlizzardTick(ServerLevel level, ServerPlayer player) {
        if (level == null || player == null || player.isSpectator()) return false;
        BlockPos pos = player.blockPosition();
        if (!level.canSeeSky(pos) || hasNearbyHeatSource(level, pos, 5)) {
            return false;
        }

        level.sendParticles(ParticleTypes.SNOWFLAKE,
                player.getX(), player.getY() + 1.2, player.getZ(),
                12, 2.2, 1.0, 2.2, 0.03);

        if (isProtectedFromBlizzard(player)) {
            player.setTicksFrozen(0);
            return false;
        }

        int nextFreeze = Math.min(player.getTicksRequiredToFreeze() + 40, player.getTicksFrozen() + 35);
        player.setTicksFrozen(nextFreeze);
        player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 0, true, true, true));
        player.displayClientMessage(Component.translatableWithFallback(
                "msg.dinoworld.hazard.blizzard_warning",
                "Extreme Blizzard! Wear Mammoth Fur armor or shelter near heat!"), true);
        return true;
    }

    private static void spawnDrop(ServerLevel level, double x, double y, double z, ItemStack stack) {
        if (stack.isEmpty()) return;
        ItemEntity drop = new ItemEntity(level, x, y, z, stack);
        drop.setDefaultPickUpDelay();
        level.addFreshEntity(drop);
    }

    // -------------------------------------------------------------------------
    // Event Listeners
    // -------------------------------------------------------------------------

    private static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer sp) || !(sp.level() instanceof ServerLevel sl)) return;

        // Powder snow & freezing immunity when wearing >= 2 Mammoth Fur pieces
        if (sp.getTicksFrozen() > 0 && isProtectedFromBlizzard(sp)) {
            sp.setTicksFrozen(0);
        }

        if (sp.tickCount % 20 != 0 || sp.isSpectator()) return;

        // Dino-Hide armor mobility pulse (>= 2 pieces)
        if (countDinoHidePieces(sp) >= 2) {
            sp.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 35, 0, true, false, false));
        }

        if (sp.isCreative()) return;

        ResourceLocation dim = sl.dimension().location();
        if (dim.equals(DinoWorld.id("dinosaur_era"))) {
            if (sl.canSeeSky(sp.blockPosition())) {
                sl.sendParticles(ParticleTypes.ASH, sp.getX(), sp.getY() + 1.8, sp.getZ(),
                        5, 2.5, 1.2, 2.5, 0.01);
                CompoundTag pdata = sp.getPersistentData();
                long nextTick = pdata.getLong(TAG_NEXT_METEOR_TICK);
                if (sp.tickCount >= nextTick && sl.random.nextInt(45) == 0) {
                    pdata.putLong(TAG_NEXT_METEOR_TICK, sp.tickCount + 400L);
                    int dx = (sl.random.nextBoolean() ? 1 : -1) * (4 + sl.random.nextInt(7));
                    int dz = (sl.random.nextBoolean() ? 1 : -1) * (4 + sl.random.nextInt(7));
                    BlockPos surface = sl.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, sp.blockPosition().offset(dx, 0, dz));
                    triggerDinosaurEraHazard(sl, sp, surface);
                }
            }
        } else if (dim.equals(DinoWorld.id("ice_age_era"))) {
            applyIceAgeBlizzardTick(sl, sp);
        }
    }

    private static void onLivingIncomingDamage(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof Player player)) return;
        if (event.getSource().is(DamageTypeTags.IS_FALL) && countDinoHidePieces(player) >= 2) {
            event.setAmount(event.getAmount() * 0.5f);
        } else if (event.getSource().is(DamageTypeTags.IS_FREEZING) && isProtectedFromBlizzard(player)) {
            event.setCanceled(true);
        }
    }

    private static void onLivingKnockBack(LivingKnockBackEvent event) {
        if (!(event.getEntity() instanceof Player player)) return;
        int pieces = countDinoHidePieces(player);
        if (pieces >= 2) {
            event.setStrength(event.getStrength() * (pieces >= 4 ? 0.5f : 0.65f));
        }
    }

    private static void onBlockBreak(BlockEvent.BreakEvent event) {
        if (event.isCanceled() || !(event.getLevel() instanceof ServerLevel sl)) return;
        Player player = event.getPlayer();
        if (player == null || player.isSpectator()) return;
        BlockState state = event.getState();
        if (!isFossilOre(state)) return;

        ItemStack main = player.getMainHandItem();
        ItemStack off = player.getOffhandItem();
        boolean hasBrush = main.getItem() instanceof ArchaeologyBrushItem || off.getItem() instanceof ArchaeologyBrushItem;
        boolean hasPick = main.getItem() instanceof FossilPickaxeItem || off.getItem() instanceof FossilPickaxeItem;
        if (!hasBrush && !hasPick) return;

        double chance = hasBrush ? 0.40 : 0.30;
        if (forceBonusDropForTest || sl.random.nextDouble() < chance) {
            boolean iceAge = BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath().contains("ice_age");
            ItemStack bonus = rollBonusFossilDrop(sl.random, iceAge);
            BlockPos pos = event.getPos();
            spawnDrop(sl, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, bonus);
            sl.sendParticles(ParticleTypes.HAPPY_VILLAGER, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5,
                    6, 0.3, 0.3, 0.3, 0.02);
        }
    }

    // -------------------------------------------------------------------------
    // Item Implementations
    // -------------------------------------------------------------------------

    private static final class CryoPodItem extends Item {
        CryoPodItem() {
            super(new Properties().stacksTo(1));
        }

        @Override
        public boolean isFoil(ItemStack stack) {
            return hasStoredEntity(stack) || super.isFoil(stack);
        }

        @Override
        public Component getName(ItemStack stack) {
            if (!hasStoredEntity(stack)) return super.getName(stack);
            CompoundTag tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
            String storedName = tag.getString(TAG_POD_NAME);
            if (storedName.isEmpty()) return super.getName(stack);
            return super.getName(stack).copy().append(" (").append(storedName).append(")");
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) {
                return InteractionResult.PASS;
            }
            if (player.level().isClientSide) {
                return InteractionResult.SUCCESS;
            }
            if (hasStoredEntity(stack)) {
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.cryo_pod.full", "Cryo Pod already contains a creature!"), true);
                return InteractionResult.FAIL;
            }
            if (dino.owner() == null || !dino.owner().equals(player.getUUID())) {
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.cryo_pod.not_owner", "You can only store your own tamed dinosaur!"), true);
                return InteractionResult.FAIL;
            }
            if (captureEntity(stack, player, dino)) {
                if (player.getAbilities().instabuild) {
                    player.setItemInHand(hand, stack);
                }
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.cryo_pod.captured", "Captured dinosaur into Cryo Pod!"), true);
                return InteractionResult.CONSUME;
            }
            return InteractionResult.FAIL;
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!hasStoredEntity(stack)) {
                return InteractionResultHolder.pass(stack);
            }
            var hit = getPlayerPOVHitResult(level, player, net.minecraft.world.level.ClipContext.Fluid.SOURCE_ONLY);
            if (hit.getType() != net.minecraft.world.phys.HitResult.Type.BLOCK) {
                return InteractionResultHolder.pass(stack);
            }
            BlockPos pos = hit.getBlockPos();
            if (!level.getFluidState(pos).is(FluidTags.WATER)) {
                return InteractionResultHolder.pass(stack);
            }
            if (!(level instanceof ServerLevel sl)) {
                return InteractionResultHolder.success(stack);
            }
            Dinosaur released = releaseEntity(stack, sl, pos);
            if (released != null) {
                if (player.getAbilities().instabuild) {
                    player.setItemInHand(hand, stack);
                }
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.cryo_pod.released", "Released %s!", released.getName()), true);
                return InteractionResultHolder.consume(stack);
            }
            return InteractionResultHolder.fail(stack);
        }

        @Override
        public InteractionResult useOn(UseOnContext ctx) {
            Level level = ctx.getLevel();
            ItemStack stack = ctx.getItemInHand();
            if (!hasStoredEntity(stack)) {
                return InteractionResult.PASS;
            }
            BlockPos clicked = ctx.getClickedPos();
            BlockState clickedState = level.getBlockState(clicked);
            boolean water = level.getFluidState(clicked).is(FluidTags.WATER);
            if (!water && (clickedState.isAir() || clickedState.getCollisionShape(level, clicked).isEmpty())) {
                return InteractionResult.PASS;
            }
            if (!(level instanceof ServerLevel sl)) {
                return InteractionResult.SUCCESS;
            }
            BlockPos spawnPos = water ? clicked : clicked.above();
            if (!water && !sl.getBlockState(spawnPos).getCollisionShape(sl, spawnPos).isEmpty()) {
                BlockPos alt = clicked.relative(ctx.getClickedFace());
                if (sl.getBlockState(alt).getCollisionShape(sl, alt).isEmpty()) {
                    spawnPos = alt;
                }
            }
            Dinosaur released = releaseEntity(stack, sl, spawnPos);
            if (released != null) {
                Player player = ctx.getPlayer();
                if (player != null) {
                    if (player.getAbilities().instabuild) {
                        player.setItemInHand(ctx.getHand(), stack);
                    }
                    player.displayClientMessage(Component.translatableWithFallback(
                            "msg.dinoworld.cryo_pod.released", "Released %s!", released.getName()), true);
                }
                return InteractionResult.CONSUME;
            }
            return InteractionResult.FAIL;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            if (hasStoredEntity(stack)) {
                CompoundTag tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
                String name = tag.getString(TAG_POD_NAME);
                String species = tag.getString(TAG_POD_SPECIES);
                int growth = tag.contains(TAG_POD_GROWTH, Tag.TAG_INT) ? tag.getInt(TAG_POD_GROWTH) : 100;
                String sex = tag.getBoolean("dw_pod_female") ? "♀" : "♂";
                tooltip.add(Component.translatableWithFallback(
                        "tooltip.dinoworld.cryo_pod.stored",
                        "Stored: %s %s (%s, %d%% growth)", name, sex, species, growth).withStyle(ChatFormatting.AQUA));
                tooltip.add(Component.translatableWithFallback(
                        "tooltip.dinoworld.cryo_pod.release_hint",
                        "Right-click a block or water surface to release").withStyle(ChatFormatting.GRAY));
            } else {
                tooltip.add(Component.translatableWithFallback(
                        "tooltip.dinoworld.cryo_pod.empty",
                        "Empty — right-click your tamed dinosaur to capture").withStyle(ChatFormatting.GRAY));
            }
        }
    }

    private static final class TrackerCollarItem extends Item {
        TrackerCollarItem() {
            super(new Properties().stacksTo(16));
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) {
                return InteractionResult.PASS;
            }
            if (player.level().isClientSide) {
                return InteractionResult.SUCCESS;
            }
            if (dino.owner() == null || !dino.owner().equals(player.getUUID())) {
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.tracker.not_owner", "You can only collar your own tamed dinosaur!"), true);
                return InteractionResult.FAIL;
            }
            if (tagTrackedDino(stack, player, dino)) {
                if (player.getAbilities().instabuild) {
                    player.setItemInHand(hand, stack);
                }
                player.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.tracker.linked", "Tracker linked to %s!", dino.getName()), true);
                return InteractionResult.CONSUME;
            }
            return InteractionResult.FAIL;
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!(level instanceof ServerLevel sl) || !(player instanceof ServerPlayer sp)) {
                return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
            }
            List<Dinosaur> tracked = locateTrackedDinos(sl, sp);
            sp.getCooldowns().addCooldown(this, 20);
            sl.playSound(null, sp.blockPosition(), SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.PLAYERS, 0.8f, 1.3f);

            if (tracked.isEmpty()) {
                sp.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.tracker.none_found", "No tracked tamed dinosaurs found in this dimension."), true);
            } else {
                Dinosaur nearest = tracked.getFirst();
                int dist = Math.max(0, (int) Math.round(Math.sqrt(nearest.distanceToSqr(sp))));
                sp.displayClientMessage(Component.translatableWithFallback(
                        "msg.dinoworld.tracker.summary",
                        "Located %d tracked dinosaur(s) — nearest: %s (%dm)",
                        tracked.size(), nearest.getName(), dist), true);
            }
            return InteractionResultHolder.sidedSuccess(stack, false);
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            CompoundTag tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
            String last = tag.getString(TAG_TRACKED_NAME);
            if (!last.isEmpty()) {
                tooltip.add(Component.translatableWithFallback(
                        "tooltip.dinoworld.tracker.last", "Last linked: %s", last).withStyle(ChatFormatting.AQUA));
            }
            tooltip.add(Component.translatableWithFallback(
                    "tooltip.dinoworld.tracker.hint",
                    "Right-click tamed dino to tag · Right-click air to locate").withStyle(ChatFormatting.GRAY));
        }
    }

    private static final class ArchaeologyBrushItem extends Item {
        ArchaeologyBrushItem() {
            super(new Properties().durability(240));
        }

        @Override
        public float getDestroySpeed(ItemStack stack, BlockState state) {
            if (isFossilOre(state) || isBrushableSoil(state)) return 6.0f;
            return super.getDestroySpeed(stack, state);
        }

        @Override
        public boolean isCorrectToolForDrops(ItemStack stack, BlockState state) {
            return isFossilOre(state) || super.isCorrectToolForDrops(stack, state);
        }

        @Override
        public boolean mineBlock(ItemStack stack, Level level, BlockState state, BlockPos pos, LivingEntity miner) {
            if (!level.isClientSide && state.getDestroySpeed(level, pos) != 0.0f) {
                stack.hurtAndBreak(1, miner, EquipmentSlot.MAINHAND);
            }
            return true;
        }

        @Override
        public InteractionResult useOn(UseOnContext ctx) {
            Level level = ctx.getLevel();
            BlockPos pos = ctx.getClickedPos();
            Player player = ctx.getPlayer();
            if (!isBrushableSoil(level.getBlockState(pos))) {
                return InteractionResult.PASS;
            }
            if (player == null || player.getCooldowns().isOnCooldown(this)) {
                return InteractionResult.PASS;
            }
            if (!(level instanceof ServerLevel sl) || !(player instanceof ServerPlayer sp)) {
                return InteractionResult.SUCCESS;
            }
            brushBlock(ctx.getItemInHand(), sl, sp, pos);
            return InteractionResult.CONSUME;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatableWithFallback(
                    "tooltip.dinoworld.archaeology_brush",
                    "+40% bonus fossil ore sample · Right-click sand/gravel/soil to brush").withStyle(ChatFormatting.GOLD));
        }
    }

    private static final class FossilPickaxeItem extends PickaxeItem {
        FossilPickaxeItem() {
            super(FOSSIL_PICKAXE_TIER, new Properties().attributes(PickaxeItem.createAttributes(FOSSIL_PICKAXE_TIER, 1.0f, -2.8f)));
        }

        @Override
        public float getDestroySpeed(ItemStack stack, BlockState state) {
            float base = super.getDestroySpeed(stack, state);
            if (isFossilOre(state)) return base * 1.35f;
            ResourceLocation id = BuiltInRegistries.BLOCK.getKey(state.getBlock());
            if (DinoWorld.ID.equals(id.getNamespace()) && Expansion.CONFIG.blocks().containsKey(id.getPath())
                    && "rock".equals(Expansion.CONFIG.blocks().get(id.getPath()).kind())) {
                return base * 1.25f;
            }
            return base;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatableWithFallback(
                    "tooltip.dinoworld.fossil_pickaxe",
                    "Fast fossil excavation · +30% bonus fossil/DNA sample").withStyle(ChatFormatting.AQUA));
        }
    }

    private static final class DinoHideArmorItem extends ArmorItem {
        private static final ResourceLocation TEXTURE_3D = DinoWorld.id("textures/models/armor/dino_hide_3d.png");

        DinoHideArmorItem(Type type) {
            super(DINO_HIDE_ARMOR, type, new Properties().durability(type.getDurability(24)));
        }

        @Override
        public ResourceLocation getArmorTexture(
                ItemStack stack,
                Entity entity,
                EquipmentSlot slot,
                ArmorMaterial.Layer layer,
                boolean innerModel) {
            return TEXTURE_3D;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatableWithFallback(
                    "tooltip.dinoworld.dino_hide_armor",
                    "2+ pieces: -50% fall damage, knockback cushion & speed pulse").withStyle(ChatFormatting.GREEN));
        }
    }

    private static final class MammothFurArmorItem extends ArmorItem {
        private static final ResourceLocation TEXTURE_3D = DinoWorld.id("textures/models/armor/mammoth_fur_3d.png");

        MammothFurArmorItem(Type type) {
            super(MAMMOTH_FUR_ARMOR, type, new Properties().durability(type.getDurability(26)));
        }

        @Override
        public ResourceLocation getArmorTexture(
                ItemStack stack,
                Entity entity,
                EquipmentSlot slot,
                ArmorMaterial.Layer layer,
                boolean innerModel) {
            return TEXTURE_3D;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatableWithFallback(
                    "tooltip.dinoworld.mammoth_fur_armor",
                    "2+ pieces: Full immunity to Ice Age blizzards & powder snow freeze").withStyle(ChatFormatting.AQUA));
        }
    }
}
