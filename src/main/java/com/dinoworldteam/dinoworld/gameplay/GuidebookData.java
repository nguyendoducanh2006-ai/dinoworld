package com.dinoworldteam.dinoworld.gameplay;

import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Objects;

public final class GuidebookData {
    public static final List<String> CATEGORIES = List.of("overview", "machines", "building", "fossils", "gear", "flora", "species");

    public record Entry(
            String id,
            String category,
            String enTitle,
            String viTitle,
            List<String> items,
            String enBody,
            String viBody,
            List<String> formulaInputs,
            String formulaOutput,
            String formulaLabelEn,
            String formulaLabelVi) {}

    public record Book(List<Entry> entries) {}

    private static volatile List<Entry> cache;

    public static List<Entry> entries() {
        if (cache == null) {
            synchronized (GuidebookData.class) {
                if (cache == null) {
                    try (var reader = new InputStreamReader(
                            Objects.requireNonNull(GuidebookData.class.getResourceAsStream("/dinoworld/guidebook.json")),
                            StandardCharsets.UTF_8)) {
                        var book = new Gson().fromJson(reader, Book.class);
                        cache = book == null || book.entries() == null ? List.of() : List.copyOf(book.entries());
                    } catch (IOException ex) {
                        throw new UncheckedIOException(ex);
                    }
                }
            }
        }
        return cache;
    }
}
