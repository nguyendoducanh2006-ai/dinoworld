package com.dinoworldteam.dinoworld.compat;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.gameplay.*;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.splicer.DnaSplicer;
import java.util.*;
import mezz.jei.api.*;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.registration.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.*;
import net.minecraft.world.item.crafting.Ingredient;
import static com.dinoworldteam.dinoworld.gameplay.Expansion.item;

// Discovered by JEI only. No common-side class references this plugin.
@JeiPlugin
public final class DinoJei implements IModPlugin {
    private static final String DNA = "dna_analyzer", ARCH = "archaeology_analyzer",
            HATCH = "egg_incubator", SPLICE = "hybrid_splicing_chamber", FOOD = "food_synthesizer";
    private final Map<String, RecipeType<Process>> types = new LinkedHashMap<>();

    public DinoJei() {
        for (String id : List.of(DNA, ARCH, HATCH, SPLICE, FOOD))
            types.put(id, RecipeType.create(DinoWorld.ID, id, Process.class));
    }

    @Override public ResourceLocation getPluginUid() { return DinoWorld.id("lab"); }

    @Override public void registerCategories(IRecipeCategoryRegistration reg) {
        types.forEach((id, type) -> reg.addRecipeCategories(new Category(
                type, item(id), reg.getJeiHelpers().getGuiHelper())));
    }

    @Override public void registerRecipeCatalysts(IRecipeCatalystRegistration reg) {
        types.forEach((id, type) -> reg.addRecipeCatalyst(new ItemStack(item(id)), type));
    }

    private record Process(List<Ingredient> inputs, List<ItemStack> outputs, Component note) {}

    private static String pct(double chance) {
        return String.format(Locale.ROOT, "%.2f%%", chance * 100);
    }
    private static Component note(String key, Object... args) {
        return Component.translatable("jei.dinoworld." + key, args);
    }
    private static List<ItemStack> one(Item value) { return List.of(new ItemStack(value)); }

    @Override public void registerRecipes(IRecipeRegistration reg) {
        Map<String,List<Process>> pages = new LinkedHashMap<>();
        types.keySet().forEach(key -> pages.put(key,new ArrayList<>()));
        for (boolean cold : new boolean[]{false,true}) {
            Ingredient fossil = cold ? Ingredient.of(item("ice_age_fossil"), item("frozen_meat"))
                    : Ingredient.of(item("mesozoic_fossil"));
            var pool = DinoRegistry.ENTRIES.stream()
                    .filter(e -> e.species().hybrid()==null && Expansion.ice(e.species())==cold)
                    .map(e -> new ItemStack(e.dna().get())).toList();
            pages.get(DNA).add(new Process(List.of(fossil),pool,
                    note("yield",pct(DinoConfig.DNA_YIELD.get() * (1-DinoConfig.DNA.get())))));
        }
        for (var e : DinoRegistry.ENTRIES) {
            var hybrid = e.species().hybrid();
            if (hybrid == null) {
                pages.get(DNA).add(new Process(List.of(Ingredient.of(e.dna().get()), Ingredient.of(Items.EGG)),
                        one(e.embryo().get()), note("failure",pct(DinoConfig.DNA.get()))));
            } else {
                pages.get(SPLICE).add(new Process(List.of(
                        Ingredient.of(item(hybrid.parents().get(0)+"_dna")),
                        Ingredient.of(item(hybrid.parents().get(1)+"_dna")),
                        Ingredient.of(item("mutagen_dna"))), one(e.embryo().get()),
                        note("splice", DnaSplicer.MUTAGEN_MIN,DnaSplicer.MUTAGEN_MAX,pct(DinoConfig.HYBRID.get()))));
            }
            // Incubation creates a live creature, never a creative spawn egg.
            pages.get(HATCH).add(new Process(List.of(Ingredient.of(e.embryo().get(),e.naturalEgg().get())),
                    List.of(),note("hatch",Component.translatable(e.type().get().getDescriptionId()),
                    DinoConfig.INCUBATION.get()/20.0,pct(DinoConfig.WARM.get()),pct(DinoConfig.COLD.get()))));
        }
        pages.get(ARCH).add(new Process(List.of(Ingredient.of(item("ancient_inscribed_stone"))),
                List.of(new ItemStack(Items.BONE_MEAL),new ItemStack(item("ancient_map_fragment"))),
                note("stone",pct(Expansion.CONFIG.fragmentChance()),pct(DinoConfig.ARCH.get()))));
        var plants = Expansion.CONFIG.blocks().entrySet().stream()
                .filter(e -> Set.of("sapling","plant","aquatic_plant").contains(e.getValue().kind()))
                .map(e -> new ItemStack(item(e.getKey()))).toList();
        pages.get(ARCH).add(new Process(List.of(Ingredient.of(item("prehistoric_plant_fossil"))),
                plants,note("plant",pct(DinoConfig.ARCH.get()))));
        for (String kind : List.of("herbivore","carnivore","fish","insect")) {
            var input = Ingredient.of(TagKey.create(Registries.ITEM,DinoWorld.id("foods/"+kind)));
            pages.get(FOOD).add(new Process(List.of(input,input),one(item(kind+"_ration")),
                    note("failure",pct(DinoConfig.FOOD.get()))));
        }
        pages.forEach((id, recipes) -> reg.addRecipes(types.get(id), recipes));
        com.mojang.logging.LogUtils.getLogger().info("DinoWorld JEI loaded {} machine categories and {} hybrid recipes",
                pages.size(), pages.get(SPLICE).size());
    }

    private static final class Category implements IRecipeCategory<Process> {
        private final RecipeType<Process> type;
        private final Item machine;
        private final IDrawable icon;
        Category(RecipeType<Process> type, Item machine, IGuiHelper gui) {
            this.type=type;
            this.machine=machine;
            this.icon=gui.createDrawableItemStack(new ItemStack(machine));
        }
        @Override public RecipeType<Process> getRecipeType() { return type; }
        @Override public Component getTitle() { return machine.getDescription(); }
        @Override public IDrawable getIcon() { return icon; }
        @Override public int getWidth() { return 156; }
        @Override public int getHeight() { return 76; }

        @Override public void setRecipe(IRecipeLayoutBuilder builder, Process p, IFocusGroup focus) {
            for (int i=0;i<p.inputs.size();i++)
                builder.addInputSlot(4+i*22,5).setStandardSlotBackground().addIngredients(p.inputs.get(i));
            if (machine==item(ARCH) && p.outputs.size()==2) {
                for (int i=0;i<2;i++) builder.addOutputSlot(108+i*22,5).setStandardSlotBackground().addItemStack(p.outputs.get(i));
            } else if (!p.outputs.isEmpty()) {
                builder.addOutputSlot(130,5).setStandardSlotBackground().addItemStacks(p.outputs);
            }
        }

        @Override public void draw(Process p, IRecipeSlotsView slots, GuiGraphics g, double x, double y) {
            var font = Minecraft.getInstance().font;
            if (!p.outputs.isEmpty()) {
                g.fill(77,12,97,14,0xff47726b);
                for (int i=0;i<5;i++) g.fill(96+i,8+i,97+i,18-i,0xff47726b);
            } else icon.draw(g,36,5);
            g.drawWordWrap(font,p.note,4,30,getWidth()-8,0xff313b46);
        }
    }
}
