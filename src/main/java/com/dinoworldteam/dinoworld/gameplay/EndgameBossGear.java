package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import java.util.EnumMap;
import java.util.List;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import com.dinoworldteam.dinoworld.registry.FabricDeferred;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;

/**
 * Endgame Deep Dark final boss entity registration plus the Primordial Scarab
 * (20 DMG / 44 armor) and Abyssal Scale (32 DMG / 58 armor) sets.
 */
public final class EndgameBossGear {
    private static final Set<String> HANDLED_ITEMS = Set.of(
            "scarab_helmet",
            "scarab_chestplate",
            "scarab_leggings",
            "scarab_boots",
            "scarab_greatsword",
            "abyssal_scale_helmet",
            "abyssal_scale_chestplate",
            "abyssal_scale_leggings",
            "abyssal_scale_boots",
            "abyssal_echo_greatsword"
    );

    public static final FabricDeferred<EntityType<?>> ENTITY_TYPES =
            FabricDeferred.create(BuiltInRegistries.ENTITY_TYPE, DinoWorld.ID);
    public static final FabricDeferred<ArmorMaterial> ARMOR_MATERIALS =
            FabricDeferred.create(BuiltInRegistries.ARMOR_MATERIAL, DinoWorld.ID);

    public static final FabricDeferred.Entry<EntityType<SculkSovereignBoss>> SCULK_SOVEREIGN =
            // Fabric accepts a null vanilla DataFixer key for custom entities. The registry assigns their IDs.
            ENTITY_TYPES.register("boss_sculk_sovereign", () -> EntityType.Builder
                    .of(SculkSovereignBoss::new, MobCategory.MONSTER)
                    .sized(5.2f, 6.8f)
                    .clientTrackingRange(16)
                    .build(null));

    public static final Holder<ArmorMaterial> SCARAB_ARMOR = Registry.registerForHolder(
            BuiltInRegistries.ARMOR_MATERIAL, DinoWorld.id("scarab"), new ArmorMaterial(
                    armorDefense(8, 12, 15, 9, 14),
                    20,
                    SoundEvents.ARMOR_EQUIP_NETHERITE,
                    () -> Ingredient.of(Expansion.item("tyrant_scarab"), Expansion.item("mammoth_scarab")),
                    List.of(new ArmorMaterial.Layer(DinoWorld.id("scarab"))),
                    6.0f,
                    0.20f
            ));

    public static final Holder<ArmorMaterial> ABYSSAL_SCALE_ARMOR = Registry.registerForHolder(
            BuiltInRegistries.ARMOR_MATERIAL, DinoWorld.id("abyssal_scale"), new ArmorMaterial(
                    armorDefense(10, 16, 20, 12, 18),
                    24,
                    SoundEvents.ARMOR_EQUIP_NETHERITE,
                    () -> Ingredient.of(Expansion.item("abyssal_boss_scale")),
                    List.of(new ArmorMaterial.Layer(DinoWorld.id("abyssal_scale"))),
                    10.0f,
                    0.25f
            ));

    private static final Tier SCARAB_TIER = new Tier() {
        @Override public int getUses() { return 4200; }
        @Override public float getSpeed() { return 10.0f; }
        @Override public float getAttackDamageBonus() { return 14.0f; }
        @Override public TagKey<Block> getIncorrectBlocksForDrops() { return BlockTags.INCORRECT_FOR_NETHERITE_TOOL; }
        @Override public int getEnchantmentValue() { return 20; }
        @Override public Ingredient getRepairIngredient() {
            return Ingredient.of(Expansion.item("tyrant_scarab"), Expansion.item("mammoth_scarab"));
        }
    };

    private static final Tier ABYSSAL_TIER = new Tier() {
        @Override public int getUses() { return 6500; }
        @Override public float getSpeed() { return 12.0f; }
        @Override public float getAttackDamageBonus() { return 24.0f; }
        @Override public TagKey<Block> getIncorrectBlocksForDrops() { return BlockTags.INCORRECT_FOR_NETHERITE_TOOL; }
        @Override public int getEnchantmentValue() { return 24; }
        @Override public Ingredient getRepairIngredient() {
            return Ingredient.of(Expansion.item("abyssal_boss_scale"));
        }
    };

    private static final WeakHashMap<Player, Long> ECHO_REPULSE_COOLDOWN = new WeakHashMap<>();

    private EndgameBossGear() {}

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
            case "scarab_helmet" -> new ScarabArmorItem(ArmorItem.Type.HELMET);
            case "scarab_chestplate" -> new ScarabArmorItem(ArmorItem.Type.CHESTPLATE);
            case "scarab_leggings" -> new ScarabArmorItem(ArmorItem.Type.LEGGINGS);
            case "scarab_boots" -> new ScarabArmorItem(ArmorItem.Type.BOOTS);
            case "scarab_greatsword" -> new ScarabGreatswordItem();
            case "abyssal_scale_helmet" -> new AbyssalScaleArmorItem(ArmorItem.Type.HELMET);
            case "abyssal_scale_chestplate" -> new AbyssalScaleArmorItem(ArmorItem.Type.CHESTPLATE);
            case "abyssal_scale_leggings" -> new AbyssalScaleArmorItem(ArmorItem.Type.LEGGINGS);
            case "abyssal_scale_boots" -> new AbyssalScaleArmorItem(ArmorItem.Type.BOOTS);
            case "abyssal_echo_greatsword" -> new AbyssalEchoGreatswordItem();
            default -> throw new IllegalArgumentException("Unhandled endgame item: " + name);
        };
    }

    public static void register() {
        ENTITY_TYPES.register();
        ARMOR_MATERIALS.register();
        FabricDefaultAttributeRegistry.register(SCULK_SOVEREIGN.get(), SculkSovereignBoss.attributes());
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            for (ServerPlayer sp : server.getPlayerList().getPlayers()) onPlayerTick(sp);
        });
        UseBlockCallback.EVENT.register((player, world, hand, hit) -> onRightClickCatalyst(player, world, player.getItemInHand(hand), hit.getBlockPos()));
    }

    public static int countScarabPieces(LivingEntity entity) {
        int count = 0;
        for (ItemStack armor : entity.getArmorSlots()) {
            if (armor.getItem() instanceof ScarabArmorItem) {
                count++;
            }
        }
        return count;
    }

    public static int countAbyssalPieces(LivingEntity entity) {
        int count = 0;
        for (ItemStack armor : entity.getArmorSlots()) {
            if (armor.getItem() instanceof AbyssalScaleArmorItem) {
                count++;
            }
        }
        return count;
    }

    private static void onPlayerTick(ServerPlayer sp) {
        int abyssal = countAbyssalPieces(sp);
        int scarab = countScarabPieces(sp);
        if (abyssal >= 4 || scarab >= 4) {
            if (sp.getTicksFrozen() > 0) {
                sp.setTicksFrozen(0);
            }
        }
        if (abyssal >= 4) {
            sp.removeEffect(MobEffects.DARKNESS);
            sp.removeEffect(MobEffects.WITHER);
        }
    }

    static float modifyIncomingDamage(LivingEntity entity, net.minecraft.world.damagesource.DamageSource source, float amount) {
        if (source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return amount;
        }
        int abyssal = countAbyssalPieces(entity);
        int scarab = countScarabPieces(entity);
        if (abyssal >= 4 && (source.is(DamageTypeTags.IS_FREEZING) || source.is(DamageTypeTags.IS_FIRE))) {
            return -1.0f;
        }
        if (scarab >= 4 && (source.is(DamageTypeTags.IS_FREEZING) || source.is(DamageTypeTags.IS_FIRE))) {
            return -1.0f;
        }
        // Flat set reduction above vanilla armor cap (up to 35% Abyssal / 20% Scarab)
        float reduction = Math.min(0.45f, abyssal * 0.0875f + scarab * 0.05f);
        float out = reduction > 0.0f ? amount * (1.0f - reduction) : amount;

        // Abyssal 4-piece emergency Echo Repulse when taking a hit below 30% HP (10s cooldown)
        if (abyssal >= 4 && entity instanceof Player player
                && player.getHealth() <= player.getMaxHealth() * 0.30f
                && player.level() instanceof ServerLevel sl) {
            long now = sl.getGameTime();
            long nextReady = ECHO_REPULSE_COOLDOWN.getOrDefault(player, 0L);
            if (now >= nextReady) {
                ECHO_REPULSE_COOLDOWN.put(player, now + 200L);
                sl.playSound(null, player.blockPosition(), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.PLAYERS, 1.2f, 1.2f);
                sl.sendParticles(ParticleTypes.SONIC_BOOM, player.getX(), player.getY() + 1.0, player.getZ(), 1, 0, 0, 0, 0);
                for (LivingEntity mob : sl.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(7.0),
                        m -> m != player && m.isAlive())) {
                    Vec3 away = mob.position().subtract(player.position());
                    if (away.lengthSqr() > 0.01) {
                        away = away.normalize().scale(1.4);
                        mob.push(away.x, 0.45, away.z);
                    }
                    mob.hurt(sl.damageSources().sonicBoom(player), 10.0f);
                }
            }
        }
        return out;
    }

    static boolean spawnSovereign(ServerLevel level, BlockPos arena) {
        var boss = SCULK_SOVEREIGN.get().create(level);
        if (boss == null) return false;
        boss.moveTo(arena.getX() + 0.5, arena.getY(), arena.getZ() + 0.5, 180.0f, 0.0f);
        return level.addFreshEntity(boss);
    }

    static boolean summonWithKey(ServerLevel world, BlockPos pos, ItemStack key, boolean creative) {
        if (!spawnSovereign(world, pos)) return false;
        if (!creative) key.shrink(1);
        return true;
    }

    private static InteractionResult onRightClickCatalyst(Player player, Level level, ItemStack stack, BlockPos clicked) {
        if (level.isClientSide || !level.dimension().equals(DeepDarkRealm.KEY)) {
            return InteractionResult.PASS;
        }
        if (!stack.is(Expansion.item("deep_dark_portal_key"))) {
            return InteractionResult.PASS;
        }
        if (!level.getBlockState(clicked).is(Blocks.SCULK_CATALYST)) {
            return InteractionResult.PASS;
        }
        BlockPos arena = DeepDarkRealm.pos(DeepDarkRealm.LAYOUT.arenaCenter());
        if (!clicked.closerThan(arena, 6.0)) {
            return InteractionResult.PASS;
        }
        ServerLevel sl = (ServerLevel) level;
        boolean alive = !sl.getEntitiesOfClass(SculkSovereignBoss.class, new AABB(arena).inflate(48.0), Entity::isAlive).isEmpty();
        if (alive) {
            player.displayClientMessage(Component.translatable("msg.dinoworld.boss.already_awake")
                    .withStyle(ChatFormatting.YELLOW), true);
            return InteractionResult.FAIL;
        }
        if (summonWithKey(sl, arena, stack, player.getAbilities().instabuild)) {
            sl.playSound(null, arena, SoundEvents.WARDEN_ROAR, SoundSource.HOSTILE, 2.0f, 0.7f);
            sl.sendParticles(ParticleTypes.SCULK_SOUL, arena.getX() + 0.5, arena.getY() + 2.0, arena.getZ() + 0.5,
                    30, 1.5, 1.5, 1.5, 0.08);
            return InteractionResult.CONSUME;
        }
        return InteractionResult.FAIL;
    }

    private static final class ScarabArmorItem extends ArmorItem {
        private static final ResourceLocation TEXTURE_3D = DinoWorld.id("textures/models/armor/scarab_3d.png");

        ScarabArmorItem(Type type) {
            super(SCARAB_ARMOR, type, new Properties()
                    .durability(type.getDurability(120))
                    .rarity(Rarity.EPIC)
                    .fireResistant());
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.scarab_armor.1").withStyle(ChatFormatting.GOLD));
            tooltip.add(Component.translatable("tooltip.dinoworld.scarab_armor.2").withStyle(ChatFormatting.AQUA));
        }
    }

    private static final class AbyssalScaleArmorItem extends ArmorItem {
        private static final ResourceLocation TEXTURE_3D = DinoWorld.id("textures/models/armor/abyssal_scale_3d.png");

        AbyssalScaleArmorItem(Type type) {
            super(ABYSSAL_SCALE_ARMOR, type, new Properties()
                    .durability(type.getDurability(280))
                    .rarity(Rarity.EPIC)
                    .fireResistant());
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.abyssal_armor.1").withStyle(ChatFormatting.AQUA));
            tooltip.add(Component.translatable("tooltip.dinoworld.abyssal_armor.2").withStyle(ChatFormatting.DARK_AQUA));
        }
    }

    private static final class ScarabGreatswordItem extends SwordItem {
        ScarabGreatswordItem() {
            super(SCARAB_TIER, new Properties()
                    .rarity(Rarity.EPIC)
                    .fireResistant()
                    .attributes(SwordItem.createAttributes(SCARAB_TIER, 5, -2.4f)
                            .withModifierAdded(Attributes.ENTITY_INTERACTION_RANGE,
                                    new AttributeModifier(DinoWorld.id("scarab_sword_reach"), 0.5, AttributeModifier.Operation.ADD_VALUE),
                                    EquipmentSlotGroup.MAINHAND)));
        }

        @Override
        public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
            target.igniteForSeconds(4.0f);
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
            if (attacker.level() instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.FLAME, target.getX(), target.getY() + target.getBbHeight() * 0.5, target.getZ(),
                        8, 0.3, 0.3, 0.3, 0.04);
                sl.sendParticles(ParticleTypes.SNOWFLAKE, target.getX(), target.getY() + target.getBbHeight() * 0.5, target.getZ(),
                        8, 0.3, 0.3, 0.3, 0.04);
            }
            return super.hurtEnemy(stack, target, attacker);
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.scarab_greatsword").withStyle(ChatFormatting.GOLD));
        }
    }

    private static final class AbyssalEchoGreatswordItem extends SwordItem {
        AbyssalEchoGreatswordItem() {
            super(ABYSSAL_TIER, new Properties()
                    .rarity(Rarity.EPIC)
                    .fireResistant()
                    .attributes(SwordItem.createAttributes(ABYSSAL_TIER, 7, -2.4f)
                            .withModifierAdded(Attributes.ENTITY_INTERACTION_RANGE,
                                    new AttributeModifier(DinoWorld.id("abyssal_sword_reach"), 1.0, AttributeModifier.Operation.ADD_VALUE),
                                    EquipmentSlotGroup.MAINHAND)));
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (player.getCooldowns().isOnCooldown(this)) {
                return InteractionResultHolder.pass(stack);
            }
            player.getCooldowns().addCooldown(this, 80);
            if (!level.isClientSide && level instanceof ServerLevel sl) {
                Vec3 eye = player.getEyePosition();
                Vec3 look = player.getLookAngle().normalize();
                sl.playSound(null, player.blockPosition(), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.PLAYERS, 1.5f, 1.15f);
                var hitIds = new java.util.HashSet<Integer>();
                for (double dist = 1.5; dist <= 14.0; dist += 1.2) {
                    Vec3 pt = eye.add(look.scale(dist));
                    sl.sendParticles(ParticleTypes.SONIC_BOOM, pt.x, pt.y, pt.z, 1, 0, 0, 0, 0);
                    sl.sendParticles(ParticleTypes.SCULK_SOUL, pt.x, pt.y, pt.z, 3, 0.25, 0.25, 0.25, 0.02);
                    AABB box = new AABB(pt.x - 1.5, pt.y - 1.5, pt.z - 1.5, pt.x + 1.5, pt.y + 1.5, pt.z + 1.5);
                    for (LivingEntity target : sl.getEntitiesOfClass(LivingEntity.class, box,
                            e -> e != player && e.isAlive() && !hitIds.contains(e.getId()))) {
                        hitIds.add(target.getId());
                        target.hurt(sl.damageSources().sonicBoom(player), 22.0f);
                        target.push(look.x * 1.1, 0.35, look.z * 1.1);
                    }
                }
                stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
            }
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tooltip, TooltipFlag flag) {
            tooltip.add(Component.translatable("tooltip.dinoworld.abyssal_echo_greatsword.1").withStyle(ChatFormatting.AQUA));
            tooltip.add(Component.translatable("tooltip.dinoworld.abyssal_echo_greatsword.2").withStyle(ChatFormatting.DARK_AQUA));
        }
    }
}
