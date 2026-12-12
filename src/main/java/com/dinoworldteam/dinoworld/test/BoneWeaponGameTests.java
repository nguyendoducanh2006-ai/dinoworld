package com.dinoworldteam.dinoworld.test;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.Expansion;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.*;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.*;
import net.minecraft.world.item.crafting.*;
import net.neoforged.neoforge.common.ItemAbilities;
import net.neoforged.neoforge.gametest.*;
import java.util.*;

@GameTestHolder("dinoworld")
@PrefixGameTestTemplate(false)
public class BoneWeaponGameTests {
    @GameTest(template="empty")
    public static void craftAndUseBoneWeapons(GameTestHelper test) {
        for (boolean spear : new boolean[]{true, false}) {
            String id = "dinosaur_bone_" + (spear ? "spear" : "sword");
            Item item = Expansion.item(id);
            test.assertTrue(item instanceof SwordItem, "Registered melee weapon: " + id);
            ItemStack stack = item.getDefaultInstance();
            test.assertTrue(stack.getMaxDamage() == 384 && stack.getMaxStackSize() == 1, "Durability/stack: " + id);
            double[] stats = {1, 4, 3};
            stack.get(DataComponents.ATTRIBUTE_MODIFIERS).forEach(EquipmentSlotGroup.MAINHAND, (attribute, modifier) -> {
                if (attribute.equals(Attributes.ATTACK_DAMAGE)) stats[0] += modifier.amount();
                if (attribute.equals(Attributes.ATTACK_SPEED)) stats[1] += modifier.amount();
                if (attribute.equals(Attributes.ENTITY_INTERACTION_RANGE)) stats[2] += modifier.amount();
            });
            test.assertTrue(Math.abs(stats[0] - (spear ? 8 : 6)) < .001, "Damage: " + id);
            test.assertTrue(Math.abs(stats[1] - (spear ? 1.1 : 1.6)) < .001, "Attack speed: " + id);
            test.assertTrue(Math.abs(stats[2] - (spear ? 3.5 : 3)) < .001, "Reach: " + id);
            test.assertTrue(item.isValidRepairItem(stack, new ItemStack(Items.BONE_BLOCK)), "Repair with bone block");
            test.assertTrue(!item.isValidRepairItem(stack, new ItemStack(Items.DIRT)), "Reject dirt repair");
            test.assertTrue(stack.canPerformAction(ItemAbilities.SWORD_SWEEP) != spear, "Only sword can sweep");
            test.assertTrue(stack.is(net.minecraft.tags.ItemTags.SWORDS), "Sword enchantment tag");

            var ingredients = new ArrayList<ItemStack>();
            String pattern = spear ? " BF SCLSL" : " F CBCLSL";
            for (char c : pattern.toCharArray()) ingredients.add(switch(c) {
                case 'B' -> new ItemStack(Items.BONE_BLOCK);
                case 'F' -> new ItemStack(Expansion.item("mesozoic_fossil"));
                case 'S' -> new ItemStack(Items.STICK);
                case 'C' -> new ItemStack(Items.COPPER_INGOT);
                case 'L' -> new ItemStack(Items.LEATHER);
                default -> ItemStack.EMPTY;
            });
            var recipe = test.getLevel().getRecipeManager().getAllRecipesFor(RecipeType.CRAFTING).stream()
                    .filter(r -> r.id().equals(DinoWorld.id(id))).findFirst().orElseThrow();
            var input = CraftingInput.of(3, 3, ingredients);
            test.assertTrue(recipe.value().matches(input, test.getLevel()), "Crafting pattern: " + id);
            ItemStack result = recipe.value().assemble(input, test.getLevel().registryAccess());
            test.assertTrue(result.is(item) && result.getCount() == 1, "Craft one weapon: " + id);
            ingredients.set(1, new ItemStack(Items.DIRT));
            test.assertTrue(!recipe.value().matches(CraftingInput.of(3, 3, ingredients), test.getLevel()), "Reject invalid ingredients");
            var player = test.makeMockPlayer(net.minecraft.world.level.GameType.SURVIVAL);
            player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, stack);
            var target = net.minecraft.world.entity.EntityType.COW.create(test.getLevel());
            item.postHurtEnemy(stack, target, player);
            test.assertTrue(stack.getDamageValue() == 1, "Hit consumes one durability: " + id);
        }
        test.succeed();
    }
}
