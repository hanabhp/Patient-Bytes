import json, os, sys
os.makedirs("figs", exist_ok=True)
d = json.load(open("results/results.json")); r = d["results"]; sw = d["sweep"]
cols = {"default":"black!70","jsq":"blue!45!black","sodaa":"violet!60!black","niyamas":"olive!60!black","patient":"green!35!black"}
with open("figs/cdf_data.tex","w") as f:
    for p, c in cols.items():
        xs = r[p]["cdf"]; n = len(xs)
        pts = " ".join(f"({x:.2f},{(i+1)/n:.3f})" for i, x in enumerate(xs))
        f.write(f"\\addplot[{c},line width=2pt] coordinates {{{pts}}};\n")
    f.write("\\legend{" + ",".join(cols) + "}\n")
with open("figs/sweep_data.tex","w") as f:
    for p, c in cols.items():
        pts = " ".join(f"({L},{sw[L][p]})" for L in sw)
        f.write(f"\\addplot[{c},line width=2pt,mark=*] coordinates {{{pts}}};\n")
    f.write("\\legend{" + ",".join(cols) + "}\n")
print("figs written")
