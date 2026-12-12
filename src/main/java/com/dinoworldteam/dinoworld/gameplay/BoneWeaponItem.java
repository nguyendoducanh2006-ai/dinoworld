package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.block.Block;
import net.neoforged.neoforge.common.ItemAbilities;
import net.neoforged.neoforge.common.ItemAbility;

/** Mid-game bone weapons: spear trades sweep and attack speed for reach and damage. */
public final class BoneWeaponItem extends SwordItem {
    private static final Tier BONE_TIER = new Tier() {
        @Override public int getUses() { return 384; }
        @Override public float getSpeed() { return 6f; }
        @Override public float getAttackDamageBonus() { return 2f; }
        @Override public TagKey<Block> getIncorrectBlocksForDrops() { return BlockTags.INCORRECT_FOR_IRON_TOOL; }
        @Override public int getEnchantmentValue() { return 14; }
        @Override public Ingredient getRepairIngredient() { return Ingredient.of(Items.BONE_BLOCK); }
    };
    private final boolean spear;

    public BoneWeaponItem(boolean spear) {
        super(BONE_TIER, new Item.Properties().attributes(attributes(spear)));
        this.spear = spear;
    }

    private static ItemAttributeModifiers attributes(boolean spear) {
        var attributes = SwordItem.createAttributes(BONE_TIER, spear ? 5 : 3, spear ? -2.9f : -2.4f);
        return spear ? attributes.withModifierAdded(Attributes.ENTITY_INTERACTION_RANGE,
                new AttributeModifier(DinoWorld.id("bone_spear_reach"), .5, AttributeModifier.Operation.ADD_VALUE),
                EquipmentSlotGroup.MAINHAND) : attributes;
    }

    @Override
    public boolean canPerformAction(ItemStack stack, ItemAbility ability) {
        return !(spear && ability == ItemAbilities.SWORD_SWEEP) && super.canPerformAction(stack, ability);
    }
}
