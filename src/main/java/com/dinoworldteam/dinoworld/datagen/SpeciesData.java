package com.dinoworldteam.dinoworld.datagen;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import net.minecraft.data.PackOutput;
import net.neoforged.neoforge.client.model.generators.ItemModelProvider;
import net.neoforged.neoforge.common.data.LanguageProvider;
import net.neoforged.neoforge.data.event.GatherDataEvent;

public final class SpeciesData {
    public static void gather(GatherDataEvent event) {
        var generator = event.getGenerator();
        var output = generator.getPackOutput();
        generator.addProvider(event.includeClient(), language(output, "en_us"));
        generator.addProvider(event.includeClient(), language(output, "vi_vn"));
        generator.addProvider(event.includeClient(), new ItemModelProvider(output, DinoWorld.ID, event.getExistingFileHelper()) {
            @Override protected void registerModels() {
                for (var entry : DinoRegistry.ENTRIES) {
                    withExistingParent(entry.egg().getId().getPath(), mcLoc("item/template_spawn_egg"));
                }
            }
        });
    }

    private static LanguageProvider language(PackOutput output, String locale) {
        return new LanguageProvider(output, DinoWorld.ID, locale) {
            @Override protected void addTranslations() {
                for (var entry : DinoRegistry.ENTRIES) {
                    boolean vi = locale.equals("vi_vn");
                    String name = vi ? entry.species().vietnameseName() : entry.species().englishName();
                    add(entry.type().get(), name);
                    add(entry.egg().get(), vi ? "Trứng triệu hồi " + name : name + " Spawn Egg");
                }
            }
        };
    }
}
