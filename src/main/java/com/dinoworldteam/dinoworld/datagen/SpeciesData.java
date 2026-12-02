package com.dinoworldteam.dinoworld.datagen;

import com.dinoworldteam.dinoworld.DinoWorld;
import net.minecraft.data.PackOutput;
import net.neoforged.neoforge.common.data.LanguageProvider;
import net.neoforged.neoforge.data.event.GatherDataEvent;

public final class SpeciesData {
    public static void gather(GatherDataEvent event) {
        var generator = event.getGenerator();
        var output = generator.getPackOutput();
        generator.addProvider(event.includeClient(), language(output, "en_us"));
        generator.addProvider(event.includeClient(), language(output, "vi_vn"));
    }

    private static LanguageProvider language(PackOutput output, String locale) {
        return new LanguageProvider(output, DinoWorld.ID, locale) {
            @Override protected void addTranslations() {
                String resource="/assets/dinoworld/lang/"+locale+".json";
                try(var reader=new java.io.InputStreamReader(java.util.Objects.requireNonNull(
                        SpeciesData.class.getResourceAsStream(resource)),java.nio.charset.StandardCharsets.UTF_8)){
                    com.google.gson.JsonParser.parseReader(reader).getAsJsonObject().entrySet()
                            .forEach(entry->add(entry.getKey(),entry.getValue().getAsString()));
                } catch(java.io.IOException ex){throw new java.io.UncheckedIOException(ex);}
            }
        };
    }
}
