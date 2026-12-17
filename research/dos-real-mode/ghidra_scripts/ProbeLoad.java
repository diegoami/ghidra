// Records the memory-block partition and CS context immediately after loading,
// before auto-analysis. Arguments: <output.tsv>
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.SegmentedAddress;
import ghidra.program.model.lang.Register;
import ghidra.program.model.mem.MemoryBlock;

public class ProbeLoad extends GhidraScript {
	@Override
	public void run() throws Exception {
		Register cs = currentProgram.getRegister("CS");
		try (PrintWriter out = new PrintWriter(Files.newBufferedWriter(Path.of(getScriptArgs()[0])))) {
			out.println("block\tstart\tend\tlength\tlinear_start\tlinear_end\tinitialized\tcs_at_start");
			for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
				String csv = "";
				if (b.getStart() instanceof SegmentedAddress) {
					var v = currentProgram.getProgramContext().getValue(cs, b.getStart(), false);
					csv = v == null ? "unset" : String.format("%04x", v.longValue());
				}
				out.printf("%s\t%s\t%s\t%d\t0x%05x\t0x%05x\t%s\t%s%n", b.getName(), b.getStart(),
					b.getEnd(), b.getSize(), b.getStart().getOffset(), b.getEnd().getOffset(),
					b.isInitialized(), csv);
			}
		}
	}
}
