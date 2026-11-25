// Preview only — print the STL files, not this script.
color([0.20, 0.45, 0.70])
    import("vita-sauna-adapter-case-bottom.stl", convexity=8);
translate([0, 70, 0])
    color([0.25, 0.55, 0.80])
        import("vita-sauna-adapter-case-lid.stl", convexity=8);
