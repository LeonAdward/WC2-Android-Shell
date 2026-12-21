"""Add a single interpolated lighting term to the existing WC2 ground pass."""


def viewer(s):
    def insert(anchor, code, *, before=False):
        nonlocal s
        if s.count(anchor) != 1:
            raise ValueError('Terrain shader hook mismatch: ' + anchor)
        s = s.replace(anchor, code + anchor if before else anchor + code)

    # The range backdrop shares the vertex source, and resident flags reuse the
    # fragment source. Only actual terrain with baked data gets WC2_RELIEF.
    # Normal bytes 128,255,128 mean level ground. The alpha byte combines
    # ambient occlusion and distant terrain blocking the north-west light.
    insert('B.Effect.ShadersStore.wc2TerrainVertexShader=`\n precision highp float;\n', """#ifdef WC2_RELIEF
 attribute vec4 reliefData;
 uniform float reliefStrength;
 varying float vGroundLight;
#endif
""")
    insert('   vSurfaceHeight=position.y;\n', """#ifdef WC2_RELIEF
   vec3 n=(reliefData.rgb*255.0-vec3(128.0))/127.0;
   float facing=dot(n,vec3(-0.55,0.63,-0.55))-0.63;
   float diffuse=clamp(0.38*facing,-0.17,0.14);
   vGroundLight=reliefStrength*max(-0.25,diffuse-0.15*reliefData.a);
#endif
""")
    insert('B.Effect.ShadersStore.wc2TerrainFragmentShader=`\n precision highp float;\n', """#ifdef WC2_RELIEF
 varying float vGroundLight;
#endif
""")
    # Modulate tint and ground equally before the flag, selection, printed
    # borders and range layers. Limit the gain to avoid channel clipping.
    insert('   vec3 landColour=mix(base.rgb,territory.rgb,territory.a);\n', """#ifdef WC2_RELIEF
   float terrainMask=smoothstep(0.08,0.58,vSurfaceHeight)*smoothstep(0.80,0.98,base.a);
   float peakChannel=max(landColour.r,max(landColour.g,landColour.b));
   landColour*=1.0+min(vGroundLight*terrainMask,1.0-peakChannel);
#endif
""")
    insert('B.ShaderStore.ShadersStoreWGSL.wc2TerrainVertexShader=`\n', """#ifdef WC2_RELIEF
 attribute reliefData : vec4<f32>;
 uniform reliefStrength : f32;
 varying vGroundLight : f32;
#endif
""")
    insert('   vertexOutputs.vSurfaceHeight=vertexInputs.position.y;\n', """#ifdef WC2_RELIEF
   let n=(vertexInputs.reliefData.rgb*255.0-vec3<f32>(128.0))/127.0;
   let facing=dot(n,vec3<f32>(-0.55,0.63,-0.55))-0.63;
   let diffuse=clamp(0.38*facing,-0.17,0.14);
   vertexOutputs.vGroundLight=uniforms.reliefStrength*max(-0.25,diffuse-0.15*vertexInputs.reliefData.a);
#endif
""")
    insert('B.ShaderStore.ShadersStoreWGSL.wc2TerrainFragmentShader=`\n', """#ifdef WC2_RELIEF
 varying vGroundLight : f32;
#endif
""")
    insert('   var landColour=mix(base.rgb,territory.rgb,territory.a);\n', """#ifdef WC2_RELIEF
   let terrainMask=smoothstep(0.08,0.58,fragmentInputs.vSurfaceHeight)*smoothstep(0.80,0.98,base.a);
   let peakChannel=max(landColour.r,max(landColour.g,landColour.b));
   landColour=landColour*(1.0+min(fragmentInputs.vGroundLight*terrainMask,1.0-peakChannel));
#endif
""")
    # Use the theatre's own altitude range. Do not wait for flags to start
    # fading in before updating the near and middle distances.
    insert('   refreshFlagViewBlend(){\n', """   terrainReliefStrength(){
    const {min,max}=this.cameraAltitudeBounds();
    const t=clamp((this.cameraAltitude()-min)/Math.max(.001,max-min),0,1);
    return 1-.88*t*(.65+.35*t*(3-2*t));
   }
   bindTerrainRelief(mesh,mat){
    if(!mesh.isVerticesDataPresent('reliefData'))return;
    mat.options.attributes.push('reliefData');
    mat.options.defines.push('#define WC2_RELIEF');
    mat.setFloat('reliefStrength',this.terrainReliefStrength());
    mat._wc2Relief=true;
   }
""", before=True)
    insert('   refreshFlagViewBlend(){\n', """    const strength=this.terrainReliefStrength();
    if(strength!==this._lastReliefStrength){
     this._lastReliefStrength=strength;
     for(const tile of this.tiles.values())if(tile.material?._wc2Relief)
      tile.material.setFloat('reliefStrength',strength);
    }
""")
    insert('     // Babylon\'s forceCompilationAsync can recursively poll isReady() with\n',
           '     this.bindTerrainRelief(mesh,mat);\n', before=True)
    return s


def flag_stroke(s):
    """Keep an opaque-looking centre with two feathered shoulders on the flag layer."""
    def change(old, new, count=1):
        nonlocal s
        if s.count(old) != count:
            raise ValueError('Flag stroke hook mismatch: ' + old)
        s = s.replace(old, new)

    # At overview scale the previous eight-unit half-width could fit into
    # a single pixel. Widen the ribbon and taper its opacity quadratically.
    change('const width=8/K;', 'const halfStroke=18,width=halfStroke/K;')
    for direction in (-1, 1):
        x, z = ('-', '+') if direction < 0 else ('+', '-')
        change(f'p[0]{x}nz*8,p[1]{z}nx*8', f'p[0]{x}nz*halfStroke,p[1]{z}nx*halfStroke')
    for decl, prefix, varying in [('float', '', ''), ('let', 'uniforms.', 'fragmentInputs.')]:
        change(f'{decl} alpha=0.52*{prefix}flagViewBlend*(1.0-smoothstep(0.0,1.0,length({varying}ribbon)));',
               f'{decl} shoulder=1.0-smoothstep(0.0,1.0,length({varying}ribbon));\n'
               f'   {decl} alpha=0.68*{prefix}flagViewBlend*shoulder*shoulder;')
    # The closer view stores a symmetric one-based distance in the zone map.
    change('Stronger 52% centreline', 'Symmetric 68% centreline')
    change('borderOpacity=0.52*smoothstep(0.0,1.0,(5.0-hop)/4.0)*landCoverage;',
           'borderOpacity=0.68*pow(smoothstep(0.0,1.0,(5.0-hop)/4.0),2.0)*landCoverage;',2)
    return s
