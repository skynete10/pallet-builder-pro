import QtQuick
import QtQuick3D
import PalletGeometry 1.0

PrincipledMaterial {
    baseColor: "#c0c5cc"
    metalness: .97
    roughness: .34
    normalStrength: .38
    opacity: 1
    emissiveFactor: Qt.vector3d(.018, .020, .023)
    lightProbe: Texture { source: "../../../assets/materials/steel/nail_studio.hdr" }
    normalMap: Texture {
        textureData: NailSteelTexture {}
        tilingModeHorizontal: Texture.Repeat
        tilingModeVertical: Texture.Repeat
        generateMipmaps: true
        mipFilter: Texture.Linear
    }
    roughnessMap: Texture {
        textureData: NailSteelTexture { roughness: true }
        tilingModeHorizontal: Texture.Repeat
        tilingModeVertical: Texture.Repeat
        generateMipmaps: true
        mipFilter: Texture.Linear
    }
}
