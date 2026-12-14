package com.dinoworldteam.dinoworld.data;

import com.google.gson.Gson;
import com.google.gson.annotations.SerializedName;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public record Species(String id, @SerializedName("english_name") String englishName,
        @SerializedName("vietnamese_name") String vietnameseName, String group, String habitat, boolean airBreather, boolean bottomDweller,
        Hitbox hitbox, double maxHealth, double attackDamage, double moveSpeed, float scale,
        String diet, @SerializedName("tameable") boolean legacyTameable, boolean rideable, String altMorphName, Hybrid hybrid,
        List<String> spawnBiomes, List<String> clips, List<String> attacks, Map<String,Double> movement) {
    public record Hitbox(float width,float height) {}
    public record Hybrid(List<String> parents,String tier) {}
    // Old manifests marked only passive taming. Care.tier now covers every registered species.
    public boolean predator() { return !diet.equals("herbivore"); }
    public boolean canRide() { return rideable || (hitbox.width() >= 1.6f && hitbox.height() >= 1.45f) || id.equals("indoraptor"); }
    public String firstClip(String... options) {
        for (String name:options) if (clips.contains(name)) return name;
        return "idle";
    }
    public static List<Species> load() {
        var stream = Objects.requireNonNull(Species.class.getResourceAsStream("/dinoworld/species.json"));
        try (var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return List.of(new Gson().fromJson(reader, Species[].class));
        } catch (IOException ex) { throw new UncheckedIOException(ex); }
    }
}