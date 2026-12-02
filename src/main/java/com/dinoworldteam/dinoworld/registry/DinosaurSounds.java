package com.dinoworldteam.dinoworld.registry;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Objects;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class DinosaurSounds {
    private DinosaurSounds() {}

    public static void register(IEventBus bus) {
        var events = DeferredRegister.<SoundEvent>create(Registries.SOUND_EVENT, DinoWorld.ID);
        var stream = Objects.requireNonNull(DinosaurSounds.class.getResourceAsStream("/assets/dinoworld/sounds.json"),
                "Missing dinosaur sound bank");
        try (var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            for (String name : JsonParser.parseReader(reader).getAsJsonObject().keySet()) {
                events.register(name, () -> SoundEvent.createVariableRangeEvent(DinoWorld.id(name)));
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read dinosaur sound bank", e);
        }
        events.register(bus);
    }
}
