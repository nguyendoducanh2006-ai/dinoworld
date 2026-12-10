package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.entity.Dinosaur;
import java.util.List;
import java.util.Locale;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import org.joml.Vector3f;

public final class WildVariantsAndScanner {
    public static final String VARIANT_NORMAL = "normal";
    public static final String VARIANT_ALPHA = "alpha";
    public static final String VARIANT_ALBINO = "albino";
    public static final String VARIANT_MELANISTIC = "melanistic";

    public static final double SCAN_RANGE = 48.0;
    public static final String TAG_DISCOVERED_SPECIES = "dw_discovered_species";
    public static final String TAG_SCAN_MILESTONES = "dw_scan_milestones";
    public static final String TAG_VARIANT = "dw_variant";
    public static final String TAG_VARIANT_ROLLED = "dw_variant_rolled";

    private static final int[] MILESTONES = {5, 15, 35, 70};

    private static final ResourceLocation MOD_HEALTH = DinoWorld.id("variant_max_health");
    private static final ResourceLocation MOD_ATTACK = DinoWorld.id("variant_attack_damage");
    private static final ResourceLocation MOD_SCALE = DinoWorld.id("variant_scale");

    private static final DustParticleOptions ALPHA_RED_GOLD_DUST =
            new DustParticleOptions(new Vector3f(1.0f, 0.35f, 0.08f), 1.35f);
    private static final DustParticleOptions ALBINO_WHITE_DUST =
            new DustParticleOptions(new Vector3f(0.96f, 0.98f, 1.0f), 1.05f);
    private static final DustParticleOptions MELANISTIC_SHADOW_DUST =
            new DustParticleOptions(new Vector3f(0.22f, 0.08f, 0.32f), 1.15f);

    public record ScanResult(
            boolean hit,
            String speciesId,
            String variant,
            boolean newlyDiscovered,
            int discoveredCount,
            int milestoneReached) {}

    private WildVariantsAndScanner() {}

    public static Item makeScannerItem() {
        return new PaleoBinocularsItem();
    }

    public static void register(IEventBus bus) {
        NeoForge.EVENT_BUS.addListener(WildVariantsAndScanner::onFinalizeSpawn);
        NeoForge.EVENT_BUS.addListener(WildVariantsAndScanner::onEntityJoinLevel);
        NeoForge.EVENT_BUS.addListener(WildVariantsAndScanner::onEntityTick);
        NeoForge.EVENT_BUS.addListener(WildVariantsAndScanner::onLivingDrops);
        NeoForge.EVENT_BUS.addListener(WildVariantsAndScanner::onPlayerClone);
    }

    public static final class PaleoBinocularsItem extends Item {
        public PaleoBinocularsItem() {
            super(new Properties().stacksTo(1));
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!(player instanceof ServerPlayer sp) || level.isClientSide) {
                return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
            }

            LivingEntity target = raycastScanTarget(level, sp, SCAN_RANGE);
            sp.getCooldowns().addCooldown(this, 10);

            if (target == null) {
                sp.displayClientMessage(
                        Component.literal("No prehistoric creature or boss in sight (48m range).")
                                .withStyle(ChatFormatting.GRAY),
                        true);
                return InteractionResultHolder.sidedSuccess(stack, false);
            }

            scanTarget(sp, target);
            return InteractionResultHolder.sidedSuccess(stack, false);
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.literal("Long-range 48m wildlife & boss scanner").withStyle(ChatFormatting.AQUA));
            tooltip.add(Component.literal("Tracks species discoveries (Milestones: 5, 15, 35, 70)").withStyle(ChatFormatting.GRAY));
        }
    }

    private static LivingEntity raycastScanTarget(Level level, Player player, double range) {
        Vec3 eye = player.getEyePosition(1.0f);
        Vec3 look = player.getViewVector(1.0f);
        Vec3 end = eye.add(look.scale(range));
        BlockHitResult blockHit = level.clip(
                new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 searchEnd = blockHit.getType() != HitResult.Type.MISS ? blockHit.getLocation() : end;
        AABB searchBox = player.getBoundingBox().expandTowards(searchEnd.subtract(eye)).inflate(1.5);
        EntityHitResult entityHit = ProjectileUtil.getEntityHitResult(
                level,
                player,
                eye,
                searchEnd,
                searchBox,
                e -> e instanceof LivingEntity le && le.isAlive() && (e instanceof Dinosaur || e instanceof EraBoss),
                0.5f);
        if (entityHit != null && entityHit.getEntity() instanceof LivingEntity living) {
            return living;
        }
        return null;
    }

    public static ScanResult scanTarget(ServerPlayer player, LivingEntity target) {
        if (player == null || target == null || (!(target instanceof Dinosaur) && !(target instanceof EraBoss))) {
            return new ScanResult(false, "", VARIANT_NORMAL, false, discoveredCount(player), 0);
        }

        String speciesId;
        String variant;
        if (target instanceof Dinosaur dino) {
            speciesId = dino.species().id();
            variant = getVariant(dino);
            sendDinosaurReadout(player, dino, variant);
        } else {
            EraBoss boss = (EraBoss) target;
            speciesId = boss.id();
            variant = boss.frost ? "boss_ice" : "boss_mesozoic";
            sendBossReadout(player, boss);
        }

        CompoundTag discovered = getOrCreateCompound(player.getPersistentData(), TAG_DISCOVERED_SPECIES);
        boolean newlyDiscovered = !discovered.getBoolean(speciesId);
        if (newlyDiscovered) {
            discovered.putBoolean(speciesId, true);
            player.getPersistentData().put(TAG_DISCOVERED_SPECIES, discovered);
            player.giveExperiencePoints(10);
        }

        int totalDiscovered = discovered.size();
        int milestoneReached = checkAndAwardMilestones(player, totalDiscovered);

        if (milestoneReached == 0) {
            player.level().playSound(
                    null,
                    player.blockPosition(),
                    newlyDiscovered ? SoundEvents.EXPERIENCE_ORB_PICKUP : SoundEvents.AMETHYST_BLOCK_CHIME,
                    SoundSource.PLAYERS,
                    0.75f,
                    newlyDiscovered ? 1.35f : 1.15f);
        }

        Expansion.award(player, "scan");
        return new ScanResult(true, speciesId, variant, newlyDiscovered, totalDiscovered, milestoneReached);
    }

    private static void sendDinosaurReadout(ServerPlayer player, Dinosaur dino, String variant) {
        String variantLabel = formatVariantLabel(variant);
        ChatFormatting variantColor = switch (variant) {
            case VARIANT_ALPHA -> ChatFormatting.GOLD;
            case VARIANT_ALBINO -> ChatFormatting.WHITE;
            case VARIANT_MELANISTIC -> ChatFormatting.DARK_PURPLE;
            default -> ChatFormatting.GREEN;
        };
        int hp = (int) Math.ceil(dino.getHealth());
        int maxHp = (int) Math.ceil(dino.getMaxHealth());
        int hunger = Care.stat(dino, "Hunger");
        int water = Care.stat(dino, "Thirst");
        int friendliness = dino.friendliness();

        String tameStatus;
        if (dino.museum()) {
            tameStatus = "Museum Specimen";
        } else if (dino.owner() != null) {
            tameStatus = player.getUUID().equals(dino.owner()) ? "Tamed (Yours)" : "Tamed";
        } else {
            tameStatus = Care.asleep(dino) ? "Wild (Sedated)" : "Wild";
        }
        String ageLabel = dino.isBaby() ? "Juvenile" : "Adult";

        MutableComponent readout = Component.literal("[Bio-Scan] ").withStyle(ChatFormatting.AQUA, ChatFormatting.BOLD)
                .append(Component.literal(dino.species().englishName()).withStyle(ChatFormatting.WHITE))
                .append(Component.literal(" | Variant: ").withStyle(ChatFormatting.GRAY))
                .append(Component.literal(variantLabel).withStyle(variantColor))
                .append(Component.literal(" | HP: " + hp + "/" + maxHp).withStyle(ChatFormatting.RED))
                .append(Component.literal(" | " + tameStatus + " (" + ageLabel + ")").withStyle(ChatFormatting.YELLOW))
                .append(Component.literal(
                        " | Hunger: " + hunger + "% Water: " + water + "% Friendliness: " + friendliness + "%")
                        .withStyle(ChatFormatting.GREEN));
        player.sendSystemMessage(readout);
        player.displayClientMessage(
                Component.literal(dino.species().englishName() + " [" + variantLabel + "] HP " + hp + "/" + maxHp)
                        .withStyle(variantColor),
                true);
    }

    private static void sendBossReadout(ServerPlayer player, EraBoss boss) {
        int hp = (int) Math.ceil(boss.getHealth());
        int maxHp = (int) Math.ceil(boss.getMaxHealth());
        String phase = hp <= 200 ? "Enraged" : "Normal";
        String era = boss.frost ? "Ice Age" : "Mesozoic";

        MutableComponent readout = Component.literal("[Boss Scan] ").withStyle(ChatFormatting.DARK_RED, ChatFormatting.BOLD)
                .append(boss.getName().copy().withStyle(ChatFormatting.GOLD))
                .append(Component.literal(" | Boss HP: " + hp + "/" + maxHp).withStyle(ChatFormatting.RED))
                .append(Component.literal(" | Phase: " + phase + " (" + era + ")").withStyle(ChatFormatting.YELLOW));
        player.sendSystemMessage(readout);
        player.displayClientMessage(
                Component.literal(boss.getName().getString() + " | HP " + hp + "/" + maxHp + " [" + phase + "]")
                        .withStyle(ChatFormatting.RED),
                true);
    }

    private static int checkAndAwardMilestones(ServerPlayer player, int totalDiscovered) {
        CompoundTag milestones = getOrCreateCompound(player.getPersistentData(), TAG_SCAN_MILESTONES);
        int highestTriggered = 0;

        for (int milestone : MILESTONES) {
            String key = "m_" + milestone;
            if (totalDiscovered >= milestone && !milestones.getBoolean(key)) {
                milestones.putBoolean(key, true);
                highestTriggered = milestone;
                grantMilestoneReward(player, milestone);
            }
        }

        if (highestTriggered > 0) {
            player.getPersistentData().put(TAG_SCAN_MILESTONES, milestones);
        }
        return highestTriggered;
    }

    private static void grantMilestoneReward(ServerPlayer player, int milestone) {
        String rewardSummary;
        switch (milestone) {
            case 5 -> {
                player.giveExperiencePoints(60);
                giveReward(player, "apex_tranq_dart", 6);
                rewardSummary = "+60 XP, 6x Apex Tranq Dart";
            }
            case 15 -> {
                player.giveExperiencePoints(150);
                giveReward(player, "mutagen_dna", 15);
                rewardSummary = "+150 XP, 15x Purple Mutagen DNA";
            }
            case 35 -> {
                player.giveExperiencePoints(350);
                giveReward(player, "dino_cryo_pod", 1);
                rewardSummary = "+350 XP, 1x Dino Cryo Pod";
            }
            case 70 -> {
                player.giveExperiencePoints(700);
                giveReward(player, "boss_locator_map", 1);
                giveReward(player, "mutagen_dna", 30);
                rewardSummary = "+700 XP, 1x Boss Locator Map, 30x Purple Mutagen DNA";
            }
            default -> {
                return;
            }
        }

        player.level().playSound(
                null,
                player.blockPosition(),
                SoundEvents.UI_TOAST_CHALLENGE_COMPLETE,
                SoundSource.PLAYERS,
                0.95f,
                1.1f);
        player.sendSystemMessage(
                Component.literal("[Field Discovery Milestone: " + milestone + " Species!] ")
                        .withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD)
                        .append(Component.literal("Rewarded: " + rewardSummary).withStyle(ChatFormatting.AQUA)));
    }

    private static void giveReward(ServerPlayer player, String itemId, int count) {
        Item item = Expansion.item(itemId);
        if (item == Items.AIR || count <= 0) return;
        ItemStack stack = new ItemStack(item, count);
        if (!player.addItem(stack)) {
            player.drop(stack, false);
        }
    }

    private static CompoundTag getOrCreateCompound(CompoundTag root, String key) {
        return root.contains(key, CompoundTag.TAG_COMPOUND) ? root.getCompound(key).copy() : new CompoundTag();
    }

    public static int discoveredCount(Player player) {
        if (player == null) return 0;
        CompoundTag data = player.getPersistentData();
        if (!data.contains(TAG_DISCOVERED_SPECIES, CompoundTag.TAG_COMPOUND)) return 0;
        return data.getCompound(TAG_DISCOVERED_SPECIES).size();
    }

    public static boolean hasDiscovered(Player player, String speciesId) {
        if (player == null || speciesId == null || speciesId.isEmpty()) return false;
        CompoundTag data = player.getPersistentData();
        return data.contains(TAG_DISCOVERED_SPECIES, CompoundTag.TAG_COMPOUND)
                && data.getCompound(TAG_DISCOVERED_SPECIES).getBoolean(speciesId);
    }

    public static String getVariant(Dinosaur dino) {
        if (dino == null) return VARIANT_NORMAL;
        return normalizeVariant(dino.getPersistentData().getString(TAG_VARIANT));
    }

    public static void assignVariant(Dinosaur dino, String variant) {
        if (dino == null) return;
        String normalized = normalizeVariant(variant);
        CompoundTag tag = dino.getPersistentData();
        tag.putBoolean(TAG_VARIANT_ROLLED, true);
        tag.putString(TAG_VARIANT, normalized);
        applyVariantTraits(dino, normalized, true);
    }

    private static String normalizeVariant(String variant) {
        if (variant == null) return VARIANT_NORMAL;
        return switch (variant.trim().toLowerCase(Locale.ROOT)) {
            case VARIANT_ALPHA -> VARIANT_ALPHA;
            case VARIANT_ALBINO -> VARIANT_ALBINO;
            case VARIANT_MELANISTIC -> VARIANT_MELANISTIC;
            default -> VARIANT_NORMAL;
        };
    }

    public static String formatVariantLabel(String variant) {
        return switch (normalizeVariant(variant)) {
            case VARIANT_ALPHA -> "Alpha";
            case VARIANT_ALBINO -> "Albino";
            case VARIANT_MELANISTIC -> "Melanistic";
            default -> "Normal";
        };
    }

    private static void applyVariantTraits(Dinosaur dino, String variant, boolean adjustHealth) {
        double prevMax = dino.getMaxHealth();

        removeVariantModifiers(dino);

        switch (variant) {
            case VARIANT_ALPHA -> {
                addModifier(dino, Attributes.MAX_HEALTH, MOD_HEALTH, 0.35, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
                addModifier(dino, Attributes.ATTACK_DAMAGE, MOD_ATTACK, 0.25, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
                addModifier(dino, Attributes.SCALE, MOD_SCALE, 0.22, AttributeModifier.Operation.ADD_VALUE);
                dino.setGlowingTag(true);
            }
            case VARIANT_ALBINO, VARIANT_MELANISTIC -> {
                addModifier(dino, Attributes.MAX_HEALTH, MOD_HEALTH, 0.15, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
                dino.setGlowingTag(false);
            }
            default -> dino.setGlowingTag(false);
        }

        dino.refreshDimensions();

        if (adjustHealth && prevMax > 0.0 && dino.isAlive()) {
            double newMax = dino.getMaxHealth();
            if (dino.getHealth() >= (float) prevMax - 0.05f) {
                dino.setHealth((float) newMax);
            } else {
                float ratio = (float) (dino.getHealth() / prevMax);
                dino.setHealth(Math.min((float) newMax, Math.max(1.0f, ratio * (float) newMax)));
            }
        }

        applyVariantName(dino, variant);

        if (!VARIANT_NORMAL.equals(variant) && dino.level() instanceof ServerLevel sl) {
            spawnVariantParticles(sl, dino, variant, 8);
        }
    }

    private static void removeVariantModifiers(Dinosaur dino) {
        removeModifier(dino, Attributes.MAX_HEALTH, MOD_HEALTH);
        removeModifier(dino, Attributes.ATTACK_DAMAGE, MOD_ATTACK);
        removeModifier(dino, Attributes.SCALE, MOD_SCALE);
    }

    private static void addModifier(
            Dinosaur dino,
            net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> attr,
            ResourceLocation id,
            double amount,
            AttributeModifier.Operation op) {
        AttributeInstance instance = dino.getAttribute(attr);
        if (instance != null) {
            instance.addOrReplacePermanentModifier(new AttributeModifier(id, amount, op));
        }
    }

    private static void removeModifier(
            Dinosaur dino,
            net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> attr,
            ResourceLocation id) {
        AttributeInstance instance = dino.getAttribute(attr);
        if (instance != null) {
            instance.removeModifier(id);
        }
    }

    private static void applyVariantName(Dinosaur dino, String variant) {
        Component existing = dino.getCustomName();
        String existingStr = existing != null ? existing.getString() : "";
        boolean hasVariantPrefix = existingStr.startsWith("[Alpha] ")
                || existingStr.startsWith("[Albino] ")
                || existingStr.startsWith("[Melanistic] ");

        if (VARIANT_NORMAL.equals(variant)) {
            if (hasVariantPrefix) {
                dino.setCustomName(null);
            }
            return;
        }

        if (existing != null && !hasVariantPrefix) {
            return;
        }

        MutableComponent baseName = dino.getType().getDescription().copy();
        MutableComponent prefixed = switch (variant) {
            case VARIANT_ALPHA -> Component.literal("[Alpha] ")
                    .withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD)
                    .append(baseName.withStyle(ChatFormatting.RED));
            case VARIANT_ALBINO -> Component.literal("[Albino] ")
                    .withStyle(ChatFormatting.WHITE, ChatFormatting.BOLD)
                    .append(baseName.withStyle(ChatFormatting.GRAY));
            case VARIANT_MELANISTIC -> Component.literal("[Melanistic] ")
                    .withStyle(ChatFormatting.DARK_PURPLE, ChatFormatting.BOLD)
                    .append(baseName.withStyle(ChatFormatting.DARK_GRAY));
            default -> baseName;
        };
        dino.setCustomName(prefixed);
    }

    private static void onFinalizeSpawn(FinalizeSpawnEvent event) {
        if (event.getLevel().isClientSide() || !(event.getEntity() instanceof Dinosaur dino)) return;
        CompoundTag tag = dino.getPersistentData();
        if (tag.getBoolean(TAG_VARIANT_ROLLED)) return;

        MobSpawnType spawnType = event.getSpawnType();
        boolean naturalWild = (spawnType == MobSpawnType.NATURAL || spawnType == MobSpawnType.CHUNK_GENERATION)
                && dino.owner() == null
                && !dino.museum()
                && !dino.isBaby();

        if (!naturalWild) {
            tag.putBoolean(TAG_VARIANT_ROLLED, true);
            return;
        }

        String rolled = rollWildVariant(dino.getRandom());
        if (!VARIANT_NORMAL.equals(rolled)) {
            assignVariant(dino, rolled);
        } else {
            tag.putBoolean(TAG_VARIANT_ROLLED, true);
            tag.putString(TAG_VARIANT, VARIANT_NORMAL);
        }
    }

    private static String rollWildVariant(RandomSource random) {
        double roll = random.nextDouble();
        // ~3.5% total chance: 1.5% Alpha, 1.0% Albino, 1.0% Melanistic
        if (roll < 0.015) return VARIANT_ALPHA;
        if (roll < 0.025) return VARIANT_ALBINO;
        if (roll < 0.035) return VARIANT_MELANISTIC;
        return VARIANT_NORMAL;
    }

    private static void onEntityJoinLevel(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide() || !(event.getEntity() instanceof Dinosaur dino)) return;
        CompoundTag tag = dino.getPersistentData();
        if (event.loadedFromDisk() || tag.contains(TAG_VARIANT)) {
            String variant = getVariant(dino);
            if (!VARIANT_NORMAL.equals(variant)) {
                applyVariantTraits(dino, variant, false);
            }
        }
        if (!tag.getBoolean(TAG_VARIANT_ROLLED)) {
            tag.putBoolean(TAG_VARIANT_ROLLED, true);
        }
    }

    private static void onEntityTick(EntityTickEvent.Post event) {
        if (!(event.getEntity() instanceof Dinosaur dino)) return;
        if (!(dino.level() instanceof ServerLevel sl) || dino.tickCount % 20 != 0 || !dino.isAlive() || dino.museum()) {
            return;
        }
        String variant = getVariant(dino);
        if (!VARIANT_NORMAL.equals(variant)) {
            spawnVariantParticles(sl, dino, variant, 3);
        }
    }

    private static void spawnVariantParticles(ServerLevel sl, Dinosaur dino, String variant, int count) {
        double cx = dino.getX();
        double cy = dino.getY() + Math.max(0.4, dino.getBbHeight() * 0.55);
        double cz = dino.getZ();
        double spreadX = Math.max(0.3, dino.getBbWidth() * 0.45);
        double spreadY = Math.max(0.25, dino.getBbHeight() * 0.35);

        switch (variant) {
            case VARIANT_ALPHA -> {
                sl.sendParticles(ALPHA_RED_GOLD_DUST, cx, cy, cz, count, spreadX, spreadY, spreadX, 0.02);
                sl.sendParticles(ParticleTypes.FLAME, cx, cy, cz, Math.max(1, count / 2), spreadX * 0.7, spreadY * 0.6, spreadX * 0.7, 0.01);
            }
            case VARIANT_ALBINO -> {
                sl.sendParticles(ALBINO_WHITE_DUST, cx, cy, cz, count, spreadX, spreadY, spreadX, 0.02);
                sl.sendParticles(ParticleTypes.END_ROD, cx, cy, cz, Math.max(1, count / 3), spreadX * 0.6, spreadY * 0.5, spreadX * 0.6, 0.01);
            }
            case VARIANT_MELANISTIC -> {
                sl.sendParticles(MELANISTIC_SHADOW_DUST, cx, cy, cz, count, spreadX, spreadY, spreadX, 0.02);
                sl.sendParticles(ParticleTypes.SMOKE, cx, cy, cz, Math.max(1, count / 3), spreadX * 0.6, spreadY * 0.5, spreadX * 0.6, 0.01);
            }
            default -> {}
        }
    }

    private static void onLivingDrops(LivingDropsEvent event) {
        if (!(event.getEntity() instanceof Dinosaur dino) || dino.level().isClientSide) return;
        if (!VARIANT_ALPHA.equals(getVariant(dino)) || dino.owner() != null || dino.museum()) return;

        Level level = dino.level();
        int mutagenCount = 4 + dino.getRandom().nextInt(7);
        Item mutagen = Expansion.item("mutagen_dna");
        if (mutagen != Items.AIR) {
            event.getDrops().add(new ItemEntity(
                    level, dino.getX(), dino.getY() + 0.3, dino.getZ(), new ItemStack(mutagen, mutagenCount)));
        }

        Item speciesDna = Expansion.item(dino.species().id() + "_dna");
        if (speciesDna != Items.AIR) {
            event.getDrops().add(new ItemEntity(
                    level, dino.getX(), dino.getY() + 0.3, dino.getZ(), new ItemStack(speciesDna, 1)));
        }
    }

    private static void onPlayerClone(PlayerEvent.Clone event) {
        CompoundTag oldData = event.getOriginal().getPersistentData();
        CompoundTag newData = event.getEntity().getPersistentData();
        if (oldData.contains(TAG_DISCOVERED_SPECIES, CompoundTag.TAG_COMPOUND)) {
            newData.put(TAG_DISCOVERED_SPECIES, oldData.getCompound(TAG_DISCOVERED_SPECIES).copy());
        }
        if (oldData.contains(TAG_SCAN_MILESTONES, CompoundTag.TAG_COMPOUND)) {
            newData.put(TAG_SCAN_MILESTONES, oldData.getCompound(TAG_SCAN_MILESTONES).copy());
        }
    }
}
