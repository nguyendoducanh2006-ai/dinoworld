package com.dinoworldteam.dinoworld.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.UncheckedIOException;
import net.minecraft.client.Minecraft;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoCube;
import software.bernie.geckolib.cache.object.GeoQuad;
import software.bernie.geckolib.cache.object.GeoVertex;

final class BlockbenchMesh {
    private BlockbenchMesh() {}

    static void attach(BakedGeoModel model, ResourceLocation location) {
        var resources = Minecraft.getInstance().getResourceManager();
        try (var reader = resources.openAsReader(location)) {
            var root = JsonParser.parseReader(reader).getAsJsonObject();
            var bones = root.getAsJsonArray("minecraft:geometry").get(0).getAsJsonObject().getAsJsonArray("bones");
            for (var item : bones) {
                var raw = item.getAsJsonObject();
                if (!raw.has("dinoworld_mesh")) continue;
                var bone = model.getBone(raw.get("name").getAsString()).orElseThrow();
                // Multiple renderer instances can share the baked model after a reload.
                if (bone.getCubes().isEmpty()) bone.getCubes().add(bake(raw.getAsJsonObject("dinoworld_mesh")));
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Could not load mesh " + location, e);
        }
    }

    private static GeoCube bake(JsonObject mesh) {
        var points = mesh.getAsJsonArray("positions");
        var positions = new Vector3f[points.size()];
        for (int i = 0; i < points.size(); i++) {
            var p = points.get(i).getAsJsonArray();
            positions[i] = new Vector3f(-value(p, 0), value(p, 1), value(p, 2)).div(16f);
        }
        var faces = mesh.getAsJsonArray("faces");
        var quads = new GeoQuad[faces.size()];
        for (int i = 0; i < faces.size(); i++) {
            var corners = faces.get(i).getAsJsonArray();
            var vertices = new GeoVertex[4];
            for (int j = 0; j < corners.size(); j++) {
                // Reverse winding to match the reflected X axis of GeckoLib's bind pose.
                var c = corners.get(corners.size() - 1 - j).getAsJsonArray();
                vertices[j] = new GeoVertex(positions[c.get(0).getAsInt()], value(c, 1), value(c, 2));
            }
            if (corners.size() == 3) vertices[3] = vertices[2];
            var origin = vertices[0].position();
            var normal = new Vector3f(vertices[1].position()).sub(origin)
                    .cross(new Vector3f(vertices[2].position()).sub(origin));
            if (normal.lengthSquared() > 0) normal.normalize();
            quads[i] = new GeoQuad(vertices, normal, Direction.getNearest(normal.x, normal.y, normal.z));
        }
        return new GeoCube(quads, Vec3.ZERO, Vec3.ZERO, new Vec3(1, 1, 1), 0, false);
    }

    private static float value(JsonArray array, int index) {
        return array.get(index).getAsFloat();
    }
}
