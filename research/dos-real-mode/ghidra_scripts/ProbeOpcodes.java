// Disassembles from <start> without auto-analysis and prints each instruction's flows.
// Arguments: <start address, e.g. 1800:0100 or 0x401100>
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

public class ProbeOpcodes extends GhidraScript {
	@Override
	public void run() throws Exception {
		Address start = currentProgram.getAddressFactory().getAddress(getScriptArgs()[0]);
		new DisassembleCommand(start, null, true).applyTo(currentProgram, monitor);
		for (Instruction i : currentProgram.getListing().getInstructions(true)) {
			StringBuilder s = new StringBuilder();
			for (Address f : i.getFlows()) {
				s.append(String.format("%s(0x%05x) ", f, f.getOffset()));
			}
			println(String.format("OPC\t%s\t%s\t%s", i.getAddress(), i, s.toString().trim()));
		}
	}
}
