package com.dinoworldteam.dinoworld.data;

import com.google.gson.Gson;
import com.google.gson.annotations.SerializedName;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Objects;

public record Species(String id, @SerializedName("english_name") String englishName,
        @SerializedName("vietnamese_name") String vietnameseName, String archetype, Stats stats,
        String rig, String geometry, float scale, float width, float height, @SerializedName("egg_base") String eggBase,
        @SerializedName("egg_spots") String eggSpots, String behavior) {

    public record Stats(double health, double speed, double damage) {}

    public static List<Species> load() {
        var stream = Objects.requireNonNull(Species.class.getResourceAsStream("/dinoworld/species.json"),
                "Missing generated species catalog");
        try (var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return List.of(new Gson().fromJson(reader, Species[].class));
        } catch (java.io.IOException ex) {
            throw new IllegalStateException("Could not read species catalog", ex);
        }
    }
}
