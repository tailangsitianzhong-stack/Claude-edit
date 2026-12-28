package lastblob.runaway;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/** Draws the ore block with two swinging legs and big eyes, using only vanilla blocks. */
public class OreRenderer extends EntityRenderer<RunawayOre> {
    private final BlockRenderDispatcher blocks;

    public OreRenderer(EntityRendererProvider.Context context) {
        super(context);
        blocks = context.getBlockRenderDispatcher();
        shadowRadius = 0.5f;
    }

    @Override
    public void render(RunawayOre ore, float yaw, float partial, PoseStack pose, MultiBufferSource buffers,
                       int light) {
        float scale = ore.getScale();
        float time = ore.tickCount + partial;
        pose.pushPose();
        pose.scale(scale, scale, scale);
        if (ore.isBegging()) {
            pose.translate(Mth.sin(time * 2.6f) * 0.05, 0, 0); // trembling
        }
        // the face always turns to the viewer, so it stares back while running away
        Vec3 camera = entityRenderDispatcher.camera.getPosition();
        Vec3 here = ore.getPosition(partial);
        pose.mulPose(Axis.YP.rotation((float) Mth.atan2(camera.x - here.x, camera.z - here.z)));

        float swing = Mth.sin(ore.walkAnimation.position(partial) * 0.9f)
            * Math.min(1f, ore.walkAnimation.speed(partial)) * 55f;
        for (int side = -1; side <= 1; side += 2) {
            pose.pushPose();
            pose.translate(side * 0.22, 0.45, 0);
            pose.mulPose(Axis.XP.rotationDegrees(swing * side));
            box(pose, buffers, light, Blocks.BLACK_CONCRETE, 0, -0.45, 0, 0.14f, 0.45f, 0.14f);
            box(pose, buffers, light, Blocks.SNOW_BLOCK, 0, -0.45, 0.07, 0.2f, 0.1f, 0.3f);
            pose.popPose();
        }

        pose.pushPose();
        pose.translate(0, Math.abs(swing) / 55f * 0.12, 0); // bounce while running
        box(pose, buffers, light, ore.body(), 0, 0.45, 0, 0.9f, 0.9f, 0.9f);
        float eye = ore.isBegging() ? 0.34f : 0.27f;
        for (int side = -1; side <= 1; side += 2) {
            box(pose, buffers, light, Blocks.SNOW_BLOCK, side * 0.2, 0.85, 0.45, eye, eye, 0.06f);
            box(pose, buffers, light, Blocks.BLACK_CONCRETE, side * 0.2, 0.89, 0.49, 0.12f, 0.14f, 0.04f);
        }
        box(pose, buffers, light, Blocks.BLACK_CONCRETE, 0, 0.62, 0.45,
            ore.isBegging() ? 0.14f : 0.3f, ore.isBegging() ? 0.14f : 0.07f, 0.04f);
        pose.popPose();
        pose.popPose();
        super.render(ore, yaw, partial, pose, buffers, light); // name tag used as a speech bubble
    }

    /** A block squeezed into a box: centred on x and z, sitting on y. */
    private void box(PoseStack pose, MultiBufferSource buffers, int light, Object block,
                     double x, double y, double z, float width, float height, float depth) {
        BlockState state = block instanceof BlockState s ? s
            : ((net.minecraft.world.level.block.Block) block).defaultBlockState();
        pose.pushPose();
        pose.translate(x - width / 2, y, z - depth / 2);
        pose.scale(width, height, depth);
        blocks.renderSingleBlock(state, pose, buffers, light, OverlayTexture.NO_OVERLAY);
        pose.popPose();
    }

    @Override
    public ResourceLocation getTextureLocation(RunawayOre ore) {
        return TextureAtlas.LOCATION_BLOCKS;
    }
}
