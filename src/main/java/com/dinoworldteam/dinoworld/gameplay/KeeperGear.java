package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;

/**
 * DinoWorld 1.4 Keeper QoL Gear:
 * - {@code dna_syringe}: non-lethal live DNA extraction from sedated wild or tamed creatures (24,000-tick cooldown per creature).
 * - {@code dino_whistle}: cycles 4 behavior modes (Wander/Follow/Stay/Guard), recalls nearby followers, and broadcasts group orders.
 * - {@code dino_medkit}: heals injured dinosaurs (35% max HP, min 12 HP), boosts friendliness, and cures poison/wither/slowness.
 * - {@code dino_stimulant}: wakes sedated/torpor dinosaurs immediately and restores thirst + brief speed burst.
 */
public final class KeeperGear {
    public static final long DNA_SAMPLE_COOLDOWN_TICKS = 24_000L;
    public static final String TAG_DNA_COOLDOWN_UNTIL = "dw_dna_sample_until";

    private static final Set<String> HANDLED_ITEMS = Set.of(
            "dna_syringe",
            "dino_whistle",
            "dino_medkit",
            "dino_stimulant"
    );

    private KeeperGear() {}

    public static boolean handlesItem(String name) {
        return name != null && HANDLED_ITEMS.contains(name);
    }

    public static Item makeItem(String name) {
        return switch (name) {
            case "dna_syringe" -> new DnaSyringeItem();
            case "dino_whistle" -> new DinoWhistleItem();
            case "dino_medkit" -> new DinoMedkitItem();
            case "dino_stimulant" -> new DinoStimulantItem();
            default -> throw new IllegalArgumentException("Unhandled keeper gear item: " + name);
        };
    }

    // -------------------------------------------------------------------------
    // Public Static Helpers (used by gameplay & GameTests)
    // -------------------------------------------------------------------------

    public static long remainingDnaCooldown(Dinosaur dino) {
        if (dino == null || dino.level() == null) return 0L;
        long until = DinoPersistentData.get(dino).getLong(TAG_DNA_COOLDOWN_UNTIL);
        return Math.max(0L, until - dino.level().getGameTime());
    }

    /**
     * Extracts 1x matching species DNA from a sedated wild dinosaur or a player's own tamed dinosaur.
     * Enforces a 1-day cooldown per entity so it pairs fairly with the 4% kill-drop balance.
     */
    public static ItemStack extractLiveDna(ServerPlayer player, Dinosaur dino, ItemStack syringe, InteractionHand hand) {
        if (player == null || dino == null || !dino.isAlive() || dino.museum()) return ItemStack.EMPTY;
        if (dino.isBaby()) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.syringe.too_young", dino.getName()), true);
            return ItemStack.EMPTY;
        }
        boolean isOwner = dino.owner() != null && dino.owner().equals(player.getUUID());
        boolean sedated = Care.asleep(dino);
        if (!isOwner && !sedated) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.syringe.need_sedate", dino.getName()), true);
            return ItemStack.EMPTY;
        }
        long cd = remainingDnaCooldown(dino);
        if (cd > 0L) {
            int mins = Math.max(1, (int) Math.ceil(cd / 1200.0));
            player.displayClientMessage(Component.translatable("msg.dinoworld.syringe.cooldown", dino.getName(), mins), true);
            return ItemStack.EMPTY;
        }

        ItemStack dnaOut = ItemStack.EMPTY;
        for (var e : DinoRegistry.ENTRIES) {
            if (e.species().id().equals(dino.species().id())) {
                dnaOut = new ItemStack(e.dna().get());
                break;
            }
        }
        if (dnaOut.isEmpty()) return ItemStack.EMPTY;

        ServerLevel sl = (ServerLevel) dino.level();
        DinoPersistentData.get(dino).putLong(TAG_DNA_COOLDOWN_UNTIL, sl.getGameTime() + DNA_SAMPLE_COOLDOWN_TICKS);
        var pData = DinoPersistentData.get(player);
        var saved = pData.getCompound(DinoPersistentData.PERSISTED_NBT_TAG);
        saved.putLong("dw_live_sampled_" + dino.species().id(), sl.getDayTime() / 24_000L);
        pData.put(DinoPersistentData.PERSISTED_NBT_TAG, saved);
        WildVariantsAndScanner.recordDiscovery(player, dino.species().id());
        if (dino.getHealth() > 2.0f) {
            dino.setHealth(Math.max(1.0f, dino.getHealth() - 1.0f));
        }
        Care.changeFriendliness(dino, -3);

        if (!player.addItem(dnaOut.copy())) {
            player.drop(dnaOut.copy(), false);
        }
        if (!player.getAbilities().instabuild && syringe != null && !syringe.isEmpty()) {
            EquipmentSlot slot = hand == InteractionHand.OFF_HAND ? EquipmentSlot.OFFHAND : EquipmentSlot.MAINHAND;
            syringe.hurtAndBreak(1, player, slot);
        }

        sl.sendParticles(ParticleTypes.ENCHANT, dino.getX(), dino.getY() + dino.getBbHeight() * 0.6, dino.getZ(),
                10, 0.35, 0.3, 0.35, 0.02);
        sl.playSound(null, dino.blockPosition(), SoundEvents.BOTTLE_FILL_DRAGONBREATH, SoundSource.PLAYERS, 0.8f, 1.35f);
        player.displayClientMessage(Component.translatable("msg.dinoworld.syringe.extracted", dnaOut.getHoverName()), true);
        return dnaOut;
    }

    public static boolean healDinosaur(Player player, Dinosaur dino) {
        if (dino == null || !dino.isAlive() || dino.museum()) return false;
        if (dino.owner() != null && player != null && !dino.owner().equals(player.getUUID())) {
            if (!dino.level().isClientSide) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.keeper.not_owner"), true);
            }
            return false;
        }
        boolean injured = dino.getHealth() < dino.getMaxHealth();
        boolean hasDebuff = dino.hasEffect(MobEffects.POISON) || dino.hasEffect(MobEffects.WITHER) || dino.hasEffect(MobEffects.MOVEMENT_SLOWDOWN);
        boolean lowBond = dino.friendliness() < 100;
        if (!injured && !hasDebuff && !lowBond) {
            if (player != null && !dino.level().isClientSide) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.medkit.full", dino.getName()), true);
            }
            return false;
        }
        float amount = Math.max(12.0f, dino.getMaxHealth() * 0.35f);
        dino.heal(amount);
        dino.removeEffect(MobEffects.POISON);
        dino.removeEffect(MobEffects.WITHER);
        dino.removeEffect(MobEffects.MOVEMENT_SLOWDOWN);
        Care.changeFriendliness(dino, 10);

        if (dino.level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.HEART, dino.getX(), dino.getY() + dino.getBbHeight() * 0.75, dino.getZ(),
                    10, 0.4, 0.35, 0.4, 0.03);
            sl.playSound(null, dino.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 0.9f, 1.25f);
        }
        if (player != null && !dino.level().isClientSide) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.medkit.used",
                    dino.getName(), (int) Math.ceil(dino.getHealth()), (int) Math.ceil(dino.getMaxHealth())), true);
        }
        return true;
    }

    public static boolean wakeDinosaur(Player player, Dinosaur dino) {
        if (dino == null || !dino.isAlive() || dino.museum()) return false;
        var data = DinoPersistentData.get(dino);
        boolean sedated = Care.asleep(dino) || data.getInt("Torpor") > 0;
        if (!sedated) {
            if (player != null && !dino.level().isClientSide) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.stimulant.awake", dino.getName()), true);
            }
            return false;
        }
        data.putInt("Sedation", 0);
        data.putInt("Torpor", 0);
        data.remove("BondPlayer");
        dino.setNoAi(false);
        dino.restPose("");
        Care.change(dino, "Thirst", 15);
        dino.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 160, 0, false, true));

        if (dino.level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.CLOUD, dino.getX(), dino.getY() + dino.getBbHeight() * 0.6, dino.getZ(),
                    12, 0.4, 0.3, 0.4, 0.05);
            sl.playSound(null, dino.blockPosition(), SoundEvents.EXPERIENCE_ORB_PICKUP, SoundSource.PLAYERS, 0.9f, 1.45f);
        }
        if (player != null && !dino.level().isClientSide) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.stimulant.used", dino.getName()), true);
        }
        return true;
    }

    public static int recallOwnedDinosaurs(ServerLevel sl, ServerPlayer player, double radius) {
        UUID ownerId = player.getUUID();
        List<Dinosaur> pets = sl.getEntitiesOfClass(Dinosaur.class,
                player.getBoundingBox().inflate(radius),
                d -> d.isAlive() && !d.museum() && ownerId.equals(d.owner()) && !Care.asleep(d)
                        && d.behaviorMode() != Dinosaur.BehaviorMode.STAY);
        int recalled = 0;
        for (Dinosaur d : pets) {
            d.setTarget(null);
            if (d.behaviorMode() == Dinosaur.BehaviorMode.WANDER) {
                d.setBehaviorMode(Dinosaur.BehaviorMode.FOLLOW);
            }
            double distSq = d.distanceToSqr(player);
            if (distSq > 28.0 * 28.0 && !d.species().habitat().equals("aquatic")) {
                BlockPos targetPos = player.blockPosition();
                if (sl.noCollision(d.getType().getDimensions().scale(d.growthScale())
                        .makeBoundingBox(targetPos.getX() + 0.5, targetPos.getY(), targetPos.getZ() + 0.5))) {
                    d.moveTo(targetPos.getX() + 0.5, targetPos.getY(), targetPos.getZ() + 0.5, player.getYRot(), 0.0f);
                }
            }
            d.getNavigation().moveTo(player, 1.25);
            sl.sendParticles(ParticleTypes.NOTE, d.getX(), d.getY() + d.getBbHeight() + 0.3, d.getZ(),
                    3, 0.25, 0.15, 0.25, 0.02);
            recalled++;
        }
        return recalled;
    }

    public static int broadcastGroupMode(ServerLevel sl, ServerPlayer player, Dinosaur.BehaviorMode targetMode, double radius) {
        UUID ownerId = player.getUUID();
        List<Dinosaur> pets = sl.getEntitiesOfClass(Dinosaur.class,
                new AABB(player.blockPosition()).inflate(radius),
                d -> d.isAlive() && !d.museum() && ownerId.equals(d.owner()) && !Care.asleep(d));
        for (Dinosaur d : pets) {
            d.setBehaviorMode(targetMode);
            if (targetMode == Dinosaur.BehaviorMode.STAY) {
                d.setTarget(null);
                d.getNavigation().stop();
            }
            sl.sendParticles(ParticleTypes.HAPPY_VILLAGER, d.getX(), d.getY() + d.getBbHeight() + 0.25, d.getZ(),
                    4, 0.25, 0.2, 0.25, 0.02);
        }
        return pets.size();
    }

    // -------------------------------------------------------------------------
    // Item Implementations
    // -------------------------------------------------------------------------

    private static final class DnaSyringeItem extends Item {
        DnaSyringeItem() {
            super(new Properties().durability(8));
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) return InteractionResult.PASS;
            if (!(player instanceof ServerPlayer sp)) return InteractionResult.SUCCESS;
            ItemStack extracted = extractLiveDna(sp, dino, stack, hand);
            return extracted.isEmpty() ? InteractionResult.FAIL : InteractionResult.CONSUME;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.dna_syringe_1").withStyle(ChatFormatting.AQUA));
            tooltip.add(Component.translatable("tooltip.dinoworld.dna_syringe_2").withStyle(ChatFormatting.GRAY));
        }
    }

    private static final class DinoWhistleItem extends Item {
        private static final String TAG_GROUP_MODE = "dw_whistle_mode";

        DinoWhistleItem() {
            super(new Properties().stacksTo(1));
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) return InteractionResult.PASS;
            if (player.level().isClientSide) return InteractionResult.SUCCESS;
            if (dino.owner() == null || !dino.owner().equals(player.getUUID())) {
                player.displayClientMessage(Component.translatable("msg.dinoworld.keeper.not_owner"), true);
                return InteractionResult.FAIL;
            }
            Dinosaur.BehaviorMode next = dino.cycleBehaviorMode();
            player.level().playSound(null, player.blockPosition(), SoundEvents.NOTE_BLOCK_FLUTE.value(),
                    SoundSource.PLAYERS, 0.9f, 1.15f + next.ordinal() * 0.12f);
            if (dino.level() instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.NOTE, dino.getX(), dino.getY() + dino.getBbHeight() + 0.3, dino.getZ(),
                        4, 0.25, 0.15, 0.25, 0.02);
            }
            player.displayClientMessage(Component.translatable("scan.dinoworld.order_changed",
                    dino.getName(), Component.translatable(next.langKey())), true);
            return InteractionResult.CONSUME;
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!(level instanceof ServerLevel sl) || !(player instanceof ServerPlayer sp)) {
                return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
            }
            sp.getCooldowns().addCooldown(this, 20);
            if (sp.isShiftKeyDown()) {
                var pData = DinoPersistentData.get(sp);
                int nextIdx = (pData.getInt(TAG_GROUP_MODE) + 1) % Dinosaur.BehaviorMode.values().length;
                pData.putInt(TAG_GROUP_MODE, nextIdx);
                Dinosaur.BehaviorMode mode = Dinosaur.BehaviorMode.byId(nextIdx);
                int count = broadcastGroupMode(sl, sp, mode, 32.0);
                sl.playSound(null, sp.blockPosition(), SoundEvents.NOTE_BLOCK_FLUTE.value(), SoundSource.PLAYERS, 1.0f, 1.35f);
                sp.displayClientMessage(Component.translatable("msg.dinoworld.whistle.group",
                        count, Component.translatable(mode.langKey())), true);
            } else {
                int recalled = recallOwnedDinosaurs(sl, sp, 48.0);
                sl.playSound(null, sp.blockPosition(), SoundEvents.NOTE_BLOCK_FLUTE.value(), SoundSource.PLAYERS, 1.0f, 1.6f);
                sp.displayClientMessage(Component.translatable(
                        recalled > 0 ? "msg.dinoworld.whistle.recalled" : "msg.dinoworld.whistle.none", recalled), true);
            }
            return InteractionResultHolder.sidedSuccess(stack, false);
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_whistle_1").withStyle(ChatFormatting.GOLD));
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_whistle_2").withStyle(ChatFormatting.GRAY));
        }
    }

    private static final class DinoMedkitItem extends Item {
        DinoMedkitItem() {
            super(new Properties().stacksTo(16));
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) return InteractionResult.PASS;
            if (player.level().isClientSide) return InteractionResult.SUCCESS;
            if (healDinosaur(player, dino)) {
                stack.consume(1, player);
                return InteractionResult.CONSUME;
            }
            return InteractionResult.FAIL;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_medkit_1").withStyle(ChatFormatting.GREEN));
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_medkit_2").withStyle(ChatFormatting.GRAY));
        }
    }

    private static final class DinoStimulantItem extends Item {
        DinoStimulantItem() {
            super(new Properties().stacksTo(16));
        }

        @Override
        public InteractionResult interactLivingEntity(ItemStack stack, Player player, LivingEntity target, InteractionHand hand) {
            if (!(target instanceof Dinosaur dino) || dino.museum()) return InteractionResult.PASS;
            if (player.level().isClientSide) return InteractionResult.SUCCESS;
            if (wakeDinosaur(player, dino)) {
                stack.consume(1, player);
                return InteractionResult.CONSUME;
            }
            return InteractionResult.FAIL;
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_stimulant_1").withStyle(ChatFormatting.YELLOW));
            tooltip.add(Component.translatable("tooltip.dinoworld.dino_stimulant_2").withStyle(ChatFormatting.GRAY));
        }
    }
}
