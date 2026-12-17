// Records post-analysis facts for the E041 synthetic fixtures.
// Arguments: <branch-census.tsv> <routines.tsv> <output.tsv> <forceMissing:true|false>
// Listing coordinates are converted with Ghidra's MZ default load segment 0x1000.
// Expected target = CS:((IP + length + signed displacement) mod 0x10000), CS unchanged.
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.SegmentedAddress;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;

public class ProbeAnalysis extends GhidraScript {
	private static final int LOAD_SEGMENT = 0x1000;

	private Address linear(long lin) {
		return currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(lin);
	}

	private String desc(Address a) {
		return a == null ? "-" : String.format("%s(0x%05x)", a, a.getOffset());
	}

	@Override
	public void run() throws Exception {
		String[] args = getScriptArgs();
		boolean force = Boolean.parseBoolean(args[3]);
		Register cs = currentProgram.getRegister("CS");
		try (PrintWriter out = new PrintWriter(Files.newBufferedWriter(Path.of(args[2])))) {
			out.println("kind\tlisting\tsource\tdecoded\tinstruction\texpected_target\tflows\t" +
				"flow_refs\tverdict\tblock\tcs\tfunction");
			List<String> census = Files.readAllLines(Path.of(args[0]));
			for (String line : census.subList(1, census.size())) {
				String[] f = line.split("\t");
				int seg = Integer.parseInt(f[2], 16), off = Integer.parseInt(f[3], 16);
				int len = Integer.parseInt(f[4]), disp = Integer.parseInt(f[5]);
				long base = (long) (seg + LOAD_SEGMENT) << 4;
				Address src = linear(base + off);
				long expectedLinear = base + ((off + len + disp) & 0xFFFF);
				Instruction insn = getInstructionAt(src);
				String decoded = "auto";
				if (insn == null && force) {
					new DisassembleCommand(src, null, true).applyTo(currentProgram, monitor);
					insn = getInstructionAt(src);
					decoded = "forced";
				}
				if (insn == null) {
					out.printf("branch\t%s:%s\t%s\tmissing\t-\t0x%05x\t-\t-\tmissing\t-\t-\t-%n", f[2],
						f[3], desc(src), expectedLinear);
					continue;
				}
				StringBuilder flows = new StringBuilder();
				boolean ok = insn.getFlows().length > 0;
				for (Address fl : insn.getFlows()) {
					flows.append(desc(fl)).append(' ');
					ok &= fl.getOffset() == expectedLinear;
				}
				StringBuilder refs = new StringBuilder();
				for (Reference r : insn.getReferencesFrom()) {
					if (r.getReferenceType().isFlow()) {
						refs.append(desc(r.getToAddress())).append(' ');
						ok &= r.getToAddress().getOffset() == expectedLinear;
					}
				}
				out.printf("branch\t%s:%s\t%s\t%s\t%s\t0x%05x\t%s\t%s\t%s\t%s\t%s\t%s%n", f[2], f[3],
					desc(insn.getAddress()), decoded, insn, expectedLinear, flows.toString().trim(),
					refs.toString().trim(), ok ? "correct" : "WRONG", blockOf(src), csAt(src, cs),
					funcOf(src));
			}
			List<String> routines = Files.readAllLines(Path.of(args[1]));
			for (String line : routines.subList(1, routines.size())) {
				String[] f = line.split("\t");
				int seg = Integer.parseInt(f[1], 16), off = Integer.parseInt(f[2], 16);
				Address a = linear(((long) (seg + LOAD_SEGMENT) << 4) + off);
				Function fn = getFunctionAt(a);
				out.printf("routine\t%s\t%s\t%s\t%s\t-\t-\t-\t%s\t%s\t%s\t%s%n", f[0], desc(a),
					getInstructionAt(a) != null ? "decoded" : "not-decoded", f[3],
					fn != null ? "function-entry" : "no-function-entry", blockOf(a), csAt(a, cs),
					funcOf(a));
			}
		}
	}

	private String blockOf(Address a) {
		MemoryBlock b = currentProgram.getMemory().getBlock(a);
		return b == null ? "-" : b.getName() + "@" + b.getStart();
	}

	private String csAt(Address a, Register cs) {
		var v = currentProgram.getProgramContext().getValue(cs, a, false);
		return v == null ? "unset" : String.format("%04x", v.longValue());
	}

	private String funcOf(Address a) {
		Function fn = getFunctionContaining(a);
		return fn == null ? "-" : fn.getName() + "@" + fn.getEntryPoint();
	}
}
