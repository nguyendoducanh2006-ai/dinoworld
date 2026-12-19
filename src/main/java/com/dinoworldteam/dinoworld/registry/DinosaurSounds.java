package com.dinoworldteam.dinoworld.registry;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Objects;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;

public final class DinosaurSounds {
    private DinosaurSounds() {}

    public static void register() {
        var stream = Objects.requireNonNull(DinosaurSounds.class.getResourceAsStream("/assets/dinoworld/sounds.json"),
                "Missing dinosaur sound bank");
        try (var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            for (String name : JsonParser.parseReader(reader).getAsJsonObject().keySet()) {
                ResourceLocation id = DinoWorld.id(name);
                Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read dinosaur sound bank", e);
        }
    }
}
