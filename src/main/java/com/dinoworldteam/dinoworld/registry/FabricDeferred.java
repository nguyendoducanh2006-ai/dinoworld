package com.dinoworldteam.dinoworld.registry;

import com.dinoworldteam.dinoworld.DinoWorld;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;
import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceLocation;

/** Lightweight Fabric replacement for DeferredRegister so existing .get() call sites stay concise. */
public final class FabricDeferred<T> {
    private final Registry<T> registry;
    private final String modId;
    private final Map<String, Supplier<? extends T>> pending = new LinkedHashMap<>();
    private final List<Entry<T>> entries = new ArrayList<>();
    private boolean registered = false;

    public FabricDeferred(Registry<T> registry, String modId) {
        this.registry = registry;
        this.modId = modId;
    }

    public static <T> FabricDeferred<T> create(Registry<T> registry, String modId) {
        return new FabricDeferred<>(registry, modId);
    }

    public <R extends T> Entry<R> register(String name, Supplier<R> factory) {
        ResourceLocation id = ResourceLocation.fromNamespaceAndPath(modId, name);
        Entry<R> entry = new Entry<>(id, factory);
        if (registered) {
            entry.value = Registry.register(registry, id, factory.get());
        } else {
            pending.put(name, () -> {
                R val = factory.get();
                entry.value = val;
                return val;
            });
        }
        @SuppressWarnings("unchecked")
        Entry<T> casted = (Entry<T>) entry;
        entries.add(casted);
        return entry;
    }

    public void register() {
        if (registered) return;
        registered = true;
        for (Map.Entry<String, Supplier<? extends T>> e : pending.entrySet()) {
            ResourceLocation id = ResourceLocation.fromNamespaceAndPath(modId, e.getKey());
            Registry.register(registry, id, e.getValue().get());
        }
        pending.clear();
    }

    public List<Entry<T>> getEntries() {
        return Collections.unmodifiableList(entries);
    }

    public static final class Entry<T> implements Supplier<T> {
        private final ResourceLocation id;
        private final Supplier<T> factory;
        private T value;

        Entry(ResourceLocation id, Supplier<T> factory) {
            this.id = id;
            this.factory = factory;
        }

        public ResourceLocation getId() {
            return id;
        }

        @Override
        public T get() {
            if (value == null) {
                throw new IllegalStateException("Registry entry not yet registered: " + id + " (" + DinoWorld.ID + ")");
            }
            return value;
        }

        public T resolve() {
            return value != null ? value : factory.get();
        }
    }
}
