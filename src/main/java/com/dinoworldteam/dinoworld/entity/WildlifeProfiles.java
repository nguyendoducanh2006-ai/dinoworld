package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import com.google.gson.Gson;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

record WildlifeProfiles(Set<String> packs, Set<String> herds, Set<String> solitary,
                        Set<String> guards, Map<String,Integer> territories,
                        Set<String> nightHunters, Set<String> liveBearing) {
    static final WildlifeProfiles DATA = load();

    private static WildlifeProfiles load() {
        try (var in = new InputStreamReader(Objects.requireNonNull(
                WildlifeProfiles.class.getResourceAsStream("/dinoworld/wildlife.json")), StandardCharsets.UTF_8)) {
            return new Gson().fromJson(in, WildlifeProfiles.class);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    boolean social(Species s) {
        return !solitary.contains(s.id()) && (!s.predator() || herds.contains(s.id()) || packs.contains(s.id()));
    }

    boolean embryo(Species s) {
        return s.group().equals("CenozoicMammalAI") || liveBearing.contains(s.id());
    }
}