# Desktop Foundation and Harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a new C# desktop repository with a lightweight repository harness, a Revit-ready architecture skeleton, and Python-backed foundations for the first-priority module families: duct sizing/network, grille/air diffusion, and ventilation/IAQ.

**Architecture:** This plan creates a new desktop repo rather than modifying the current Streamlit repo directly. The new repo uses a contract-first structure with `Core.Domain`, `Core.Application`, `Adapters.Python`, and `Desktop.App`, while the current Python repo remains the source-of-behavior baseline. The harness layer adds `AGENTS.md`, decisions, validation cases, and module inventory so future agent work stays disciplined and traceable.

**Tech Stack:** .NET 9 SDK, C#, WPF, xUnit, Python 3.11, JSON, Git

## Scope Split

This plan intentionally covers only the first sub-project from the product spec:

- desktop repository bootstrap
- repository harness
- architecture skeleton
- Python adapter skeleton
- sample-case validation harness

This plan does **not** port deep engineering logic yet. It also explicitly excludes ESP from the first implementation wave.

---

### Task 1: Create the new desktop repository and solution skeleton

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\.gitignore`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\README.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\UltimateHvacDesktop.sln`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Domain\Core.Domain.csproj`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Core.Application.csproj`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Adapters.Python\Adapters.Python.csproj`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\Desktop.App.csproj`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Core.Application.Tests.csproj`

- [ ] **Step 1: Create the repository root**

Run:

```powershell
New-Item -ItemType Directory -Force D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git init
```

Expected:

```text
Initialized empty Git repository
```

- [ ] **Step 2: Create the .NET solution and projects**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet new sln -n UltimateHvacDesktop
dotnet new classlib -n Core.Domain -o src\Core.Domain
dotnet new classlib -n Core.Application -o src\Core.Application
dotnet new classlib -n Adapters.Python -o src\Adapters.Python
dotnet new wpf -n Desktop.App -o src\Desktop.App
dotnet new xunit -n Core.Application.Tests -o tests\Core.Application.Tests
dotnet sln add src\Core.Domain\Core.Domain.csproj
dotnet sln add src\Core.Application\Core.Application.csproj
dotnet sln add src\Adapters.Python\Adapters.Python.csproj
dotnet sln add src\Desktop.App\Desktop.App.csproj
dotnet sln add tests\Core.Application.Tests\Core.Application.Tests.csproj
dotnet add src\Core.Application\Core.Application.csproj reference src\Core.Domain\Core.Domain.csproj
dotnet add src\Adapters.Python\Adapters.Python.csproj reference src\Core.Application\Core.Application.csproj
dotnet add src\Desktop.App\Desktop.App.csproj reference src\Core.Application\Core.Application.csproj
dotnet add tests\Core.Application.Tests\Core.Application.Tests.csproj reference src\Core.Application\Core.Application.csproj
```

Expected:

```text
The template "Solution File" was created successfully.
Project `...` added to the solution.
Reference `..\..\src\Core.Domain\Core.Domain.csproj` added to the project.
```

- [ ] **Step 3: Add repository-level ignore rules**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\.gitignore`:

```gitignore
bin/
obj/
.vs/
TestResults/
artifacts/
*.user
*.suo
*.cache
*.pdb
.idea/
.vscode/
python-runtime/
sample-output/
```

- [ ] **Step 4: Add a repository README that sets the mission**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\README.md`:

```md
# Ultimate HVAC Desktop

Practical HVAC engineering desktop suite for real design workflows.

## Phase 1 Scope

- Desktop shell
- Repository harness
- Contract-first architecture
- Python-backed adapters for trusted existing modules
- Initial focus on:
  - duct sizing and network
  - grille and air diffusion
  - ventilation and IAQ

## Not in Phase 1

- Deep Revit integration
- Full module porting to C#
- ESP migration
```

- [ ] **Step 5: Verify the solution builds cleanly**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet build UltimateHvacDesktop.sln
```

Expected:

```text
Build succeeded.
0 Warning(s)
0 Error(s)
```

- [ ] **Step 6: Commit the bootstrap**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add .
git commit -m "chore: bootstrap ultimate hvac desktop solution"
```

Expected:

```text
[main ...] chore: bootstrap ultimate hvac desktop solution
```

---

### Task 2: Build the lightweight repository harness for disciplined agent work

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\AGENTS.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\decisions\README.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\decisions\2026-06-18-phase-1-scope.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\validation\README.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\validation\sample-case-matrix.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\module-inventory.md`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\roadmap.md`

- [ ] **Step 1: Create the documentation folders**

Run:

```powershell
New-Item -ItemType Directory -Force D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\decisions
New-Item -ItemType Directory -Force D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\validation
```

Expected:

```text
Directory: D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs
```

- [ ] **Step 2: Write `AGENTS.md` with repo working rules**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\AGENTS.md`:

```md
# AGENTS.md

## Product intent

Ultimate HVAC Desktop is a practical engineering suite for HVAC workflows.
The current Python repo at `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR` is the trusted source-of-behavior baseline.

## Phase 1 focus

- Duct sizing and network
- Grille and air diffusion
- Ventilation and IAQ

## Explicitly out of scope for phase 1

- ESP migration
- Revit plugin implementation
- Full Python-to-C# rewrite

## Rules for changes

1. Never move engineering logic into WPF code-behind.
2. Define contracts before adding module behavior.
3. Keep Python adapters thin and deterministic.
4. Every migrated behavior needs at least one sample-case validation.
5. If a module is uncertain, keep it in Python until validation is stable.
```

- [ ] **Step 3: Write the phase-1 decision record**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\decisions\2026-06-18-phase-1-scope.md`:

```md
# Decision: Phase 1 scope

## Status

Accepted

## Decision

Phase 1 builds the desktop shell, harness, contracts, and Python-backed module bridges for:

- duct sizing and network
- grille and air diffusion
- ventilation and IAQ

ESP is intentionally excluded from migration in phase 1.

## Why

- The existing Python implementation is already useful in these areas.
- ESP is not yet valuable enough to justify early migration.
- Revit readiness depends more on clean architecture than on broad module count.
```

- [ ] **Step 4: Create the validation matrix file**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\validation\sample-case-matrix.md`:

```md
# Sample Case Matrix

| Module | Case ID | Python Source | Expected Outcome | Status |
|---|---|---|---|---|
| DuctSizing | DS-001 | `ui/page_duct_sizing.py` | Standard sizing case returns same recommended size set | Pending |
| GrilleSizing | GS-001 | `ui/page_grille_sizing.py` | Standard grille case returns same free-area and velocity check | Pending |
| VentilationIAQ | VI-001 | `ui/page_ventilation.py` / `ui/page_iaq.py` | Baseline ventilation recommendation stays within current Python output | Pending |
```

- [ ] **Step 5: Create the module inventory**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\module-inventory.md`:

```md
# Module Inventory

| Module Family | Current Python State | Migration Priority | Notes |
|---|---|---|---|
| Duct sizing and network | Trusted | High | Anchor module for desktop credibility |
| Grille and air diffusion | Trusted | High | Strong differentiation feature |
| Ventilation and IAQ | Useful | High | Good for guided engineering flow |
| Smoke tools | Useful | Later | Keep in Python longer |
| Psychrometric tools | Useful | Later | Separate migration plan |
| ESP | Weak / low value | Excluded phase 1 | Revisit later |
| Pipe / hydronic | Future | Later | Architecture-ready only |
```

- [ ] **Step 6: Create the roadmap file**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\roadmap.md`:

```md
# Roadmap

## Phase 1

- Harness
- Desktop shell
- Contracts
- Python adapters
- Validation cases

## Phase 2

- Migrate selected stable logic to C#
- Improve weak Python areas before migration

## Phase 3

- Revit-ready application services
- First integration spike
```

- [ ] **Step 7: Commit the harness**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add AGENTS.md docs README.md
git commit -m "docs: add repository harness and phase scope"
```

Expected:

```text
[main ...] docs: add repository harness and phase scope
```

---

### Task 3: Define the shared contracts for the three priority module families

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Domain\Modules\ModuleKey.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\IEngineeringModule.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\EngineeringWarning.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\EngineeringRecommendation.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\DuctSizing\DuctSizingRequest.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\DuctSizing\DuctSizingResponse.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\GrilleSizing\GrilleSizingRequest.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\GrilleSizing\GrilleSizingResponse.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\VentilationIaq\VentilationIaqRequest.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\VentilationIaq\VentilationIaqResponse.cs`
- Test: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Contracts\ContractShapeTests.cs`

- [ ] **Step 1: Write a failing test for the contract surface**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Contracts\ContractShapeTests.cs`:

```csharp
using Core.Application.Contracts.DuctSizing;
using Core.Application.Contracts.GrilleSizing;
using Core.Application.Contracts.VentilationIaq;

namespace Core.Application.Tests.Contracts;

public class ContractShapeTests
{
    [Fact]
    public void DuctSizingRequest_ShouldExposeFlowAndVelocityTargets()
    {
        var request = new DuctSizingRequest(1200, 6.0, "supply");

        Assert.Equal(1200, request.FlowM3h);
        Assert.Equal(6.0, request.TargetVelocityMs);
        Assert.Equal("supply", request.ServiceType);
    }

    [Fact]
    public void GrilleSizingRequest_ShouldExposeFreeAreaInputs()
    {
        var request = new GrilleSizingRequest("slot_2", 800, 38.0);

        Assert.Equal("slot_2", request.GrilleType);
        Assert.Equal(800, request.FlowM3h);
        Assert.Equal(38.0, request.FreeAreaPercent);
    }

    [Fact]
    public void VentilationIaqRequest_ShouldExposeAreaOccupancyAndOutdoorAir()
    {
        var request = new VentilationIaqRequest(150, 18, 12.5);

        Assert.Equal(150, request.AreaM2);
        Assert.Equal(18, request.OccupantCount);
        Assert.Equal(12.5, request.OutdoorAirLsPerPerson);
    }
}
```

- [ ] **Step 2: Run the tests and verify failure**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter ContractShapeTests
```

Expected:

```text
error CS0246: The type or namespace name 'DuctSizingRequest' could not be found
```

- [ ] **Step 3: Add the contract code**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\DuctSizing\DuctSizingRequest.cs`:

```csharp
namespace Core.Application.Contracts.DuctSizing;

public sealed record DuctSizingRequest(
    double FlowM3h,
    double TargetVelocityMs,
    string ServiceType
);
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\DuctSizing\DuctSizingResponse.cs`:

```csharp
namespace Core.Application.Contracts.DuctSizing;

public sealed record DuctSizingResponse(
    string SuggestedSize,
    double ActualVelocityMs,
    IReadOnlyList<string> Notes
);
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\GrilleSizing\GrilleSizingRequest.cs`:

```csharp
namespace Core.Application.Contracts.GrilleSizing;

public sealed record GrilleSizingRequest(
    string GrilleType,
    double FlowM3h,
    double FreeAreaPercent
);
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\GrilleSizing\GrilleSizingResponse.cs`:

```csharp
namespace Core.Application.Contracts.GrilleSizing;

public sealed record GrilleSizingResponse(
    string SuggestedFaceSize,
    double FaceVelocityMs,
    IReadOnlyList<string> Warnings
);
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\VentilationIaq\VentilationIaqRequest.cs`:

```csharp
namespace Core.Application.Contracts.VentilationIaq;

public sealed record VentilationIaqRequest(
    double AreaM2,
    int OccupantCount,
    double OutdoorAirLsPerPerson
);
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Core.Application\Contracts\VentilationIaq\VentilationIaqResponse.cs`:

```csharp
namespace Core.Application.Contracts.VentilationIaq;

public sealed record VentilationIaqResponse(
    double RequiredOutdoorAirLs,
    string Recommendation,
    IReadOnlyList<string> Warnings
);
```

- [ ] **Step 4: Re-run the contract tests**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter ContractShapeTests
```

Expected:

```text
Passed!  - Failed: 0, Passed: 3
```

- [ ] **Step 5: Commit the contracts**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add src tests
git commit -m "feat: add shared contracts for phase 1 modules"
```

Expected:

```text
[main ...] feat: add shared contracts for phase 1 modules
```

---

### Task 4: Create the Python adapter seam and validation fixture pipeline

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Adapters.Python\PythonPaths.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Adapters.Python\PythonModuleRunner.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\scripts\run_module_case.py`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\duct-sizing-case.json`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\grille-sizing-case.json`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\ventilation-iaq-case.json`
- Test: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Adapters\PythonPathTests.cs`

- [ ] **Step 1: Write the failing path test**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Adapters\PythonPathTests.cs`:

```csharp
using Adapters.Python;

namespace Core.Application.Tests.Adapters;

public class PythonPathTests
{
    [Fact]
    public void PythonRepoPath_ShouldPointToExistingCalculatorRepo()
    {
        var path = PythonPaths.CalculatorRepoRoot;

        Assert.Contains("01.DUCT_CALCULATOR", path);
        Assert.True(Directory.Exists(path));
    }
}
```

- [ ] **Step 2: Run the test and verify failure**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter PythonPathTests
```

Expected:

```text
error CS0103: The name 'PythonPaths' does not exist in the current context
```

- [ ] **Step 3: Add the adapter seam**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Adapters.Python\PythonPaths.cs`:

```csharp
namespace Adapters.Python;

public static class PythonPaths
{
    public const string CalculatorRepoRoot =
        @"D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR";
}
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Adapters.Python\PythonModuleRunner.cs`:

```csharp
using System.Diagnostics;

namespace Adapters.Python;

public sealed class PythonModuleRunner
{
    public async Task<string> RunAsync(string scriptPath, string caseFilePath)
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = "python",
            Arguments = $"\"{scriptPath}\" \"{caseFilePath}\"",
            WorkingDirectory = PythonPaths.CalculatorRepoRoot,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false
        };

        using var process = Process.Start(startInfo)
            ?? throw new InvalidOperationException("Could not start python process.");

        var stdout = await process.StandardOutput.ReadToEndAsync();
        var stderr = await process.StandardError.ReadToEndAsync();

        await process.WaitForExitAsync();

        if (process.ExitCode != 0)
        {
            throw new InvalidOperationException(stderr);
        }

        return stdout;
    }
}
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\scripts\run_module_case.py`:

```python
import json
import sys
from pathlib import Path


def main() -> None:
    case_path = Path(sys.argv[1])
    payload = json.loads(case_path.read_text(encoding="utf-8"))
    print(json.dumps({
        "module": payload["module"],
        "case_id": payload["case_id"],
        "status": "placeholder-ok"
    }))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Add the first fixture cases**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\duct-sizing-case.json`:

```json
{
  "module": "duct-sizing",
  "case_id": "DS-001",
  "input": {
    "flow_m3h": 1200,
    "target_velocity_ms": 6.0,
    "service_type": "supply"
  }
}
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\grille-sizing-case.json`:

```json
{
  "module": "grille-sizing",
  "case_id": "GS-001",
  "input": {
    "grille_type": "slot_2",
    "flow_m3h": 800,
    "free_area_percent": 38.0
  }
}
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\fixtures\ventilation-iaq-case.json`:

```json
{
  "module": "ventilation-iaq",
  "case_id": "VI-001",
  "input": {
    "area_m2": 150,
    "occupant_count": 18,
    "outdoor_air_ls_per_person": 12.5
  }
}
```

- [ ] **Step 5: Re-run the adapter path test**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter PythonPathTests
```

Expected:

```text
Passed!  - Failed: 0, Passed: 1
```

- [ ] **Step 6: Smoke-test the Python runner**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
python scripts\run_module_case.py tests\fixtures\duct-sizing-case.json
```

Expected:

```json
{"module": "duct-sizing", "case_id": "DS-001", "status": "placeholder-ok"}
```

- [ ] **Step 7: Commit the adapter seam**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add src scripts tests docs
git commit -m "feat: add python adapter seam and validation fixtures"
```

Expected:

```text
[main ...] feat: add python adapter seam and validation fixtures
```

---

### Task 5: Build the desktop shell for the first three module families

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\App.xaml`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\MainWindow.xaml`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\MainWindow.xaml.cs`
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\ViewModels\ShellViewModel.cs`

- [ ] **Step 1: Write a shell view-model test**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\tests\Core.Application.Tests\Shell\ShellViewModelTests.cs`:

```csharp
using Desktop.App.ViewModels;

namespace Core.Application.Tests.Shell;

public class ShellViewModelTests
{
    [Fact]
    public void Shell_ShouldExposePhase1ModuleTabs()
    {
        var vm = new ShellViewModel();

        Assert.Contains("Duct", vm.ModuleNames);
        Assert.Contains("Grille", vm.ModuleNames);
        Assert.Contains("Ventilation", vm.ModuleNames);
        Assert.DoesNotContain("ESP", vm.ModuleNames);
    }
}
```

- [ ] **Step 2: Run the shell test and verify failure**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter ShellViewModelTests
```

Expected:

```text
error CS0246: The type or namespace name 'ShellViewModel' could not be found
```

- [ ] **Step 3: Add the shell view model**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\ViewModels\ShellViewModel.cs`:

```csharp
namespace Desktop.App.ViewModels;

public sealed class ShellViewModel
{
    public IReadOnlyList<string> ModuleNames { get; } =
        new[] { "Duct", "Grille", "Ventilation" };
}
```

- [ ] **Step 4: Wire the main window to the shell**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\MainWindow.xaml`:

```xml
<Window x:Class="Desktop.App.MainWindow"
        xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        xmlns:d="http://schemas.microsoft.com/expression/blend/2008"
        xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
        mc:Ignorable="d"
        Title="Ultimate HVAC Desktop"
        Width="1280"
        Height="820">
    <Grid>
        <Grid.ColumnDefinitions>
            <ColumnDefinition Width="240" />
            <ColumnDefinition Width="*" />
        </Grid.ColumnDefinitions>

        <Border Background="#1E1F22" Padding="16">
            <StackPanel>
                <TextBlock Text="Ultimate HVAC"
                           Foreground="White"
                           FontSize="24"
                           FontWeight="Bold"
                           Margin="0 0 0 16" />
                <ItemsControl ItemsSource="{Binding ModuleNames}">
                    <ItemsControl.ItemTemplate>
                        <DataTemplate>
                            <Border Margin="0 0 0 8" Padding="12" Background="#2A2D33" CornerRadius="10">
                                <TextBlock Text="{Binding}" Foreground="White" FontSize="16" />
                            </Border>
                        </DataTemplate>
                    </ItemsControl.ItemTemplate>
                </ItemsControl>
            </StackPanel>
        </Border>

        <Grid Grid.Column="1" Background="#F7F3EC">
            <Grid.RowDefinitions>
                <RowDefinition Height="Auto" />
                <RowDefinition Height="*" />
            </Grid.RowDefinitions>

            <TextBlock Margin="24 24 24 12"
                       FontSize="28"
                       FontWeight="SemiBold"
                       Text="Phase 1 desktop shell" />

            <Grid Grid.Row="1" Margin="24">
                <Grid.ColumnDefinitions>
                    <ColumnDefinition Width="1.2*" />
                    <ColumnDefinition Width="1*" />
                </Grid.ColumnDefinitions>
                <Border Grid.Column="0" Margin="0 0 12 0" Background="White" CornerRadius="18" Padding="20">
                    <TextBlock Text="Input panel placeholder" FontSize="18" />
                </Border>
                <Border Grid.Column="1" Margin="12 0 0 0" Background="White" CornerRadius="18" Padding="20">
                    <TextBlock Text="Results and warnings placeholder" FontSize="18" />
                </Border>
            </Grid>
        </Grid>
    </Grid>
</Window>
```

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\src\Desktop.App\MainWindow.xaml.cs`:

```csharp
using Desktop.App.ViewModels;

namespace Desktop.App;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        DataContext = new ShellViewModel();
    }
}
```

- [ ] **Step 5: Re-run the shell test and launch the app**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
dotnet test tests\Core.Application.Tests\Core.Application.Tests.csproj --filter ShellViewModelTests
dotnet build src\Desktop.App\Desktop.App.csproj
```

Expected:

```text
Passed!  - Failed: 0, Passed: 1
Build succeeded.
```

- [ ] **Step 6: Commit the shell**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add src tests
git commit -m "feat: add phase 1 desktop shell"
```

Expected:

```text
[main ...] feat: add phase 1 desktop shell
```

---

### Task 6: Capture the first execution handoff and next-plan queue

**Files:**
- Create: `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\next-plans.md`

- [ ] **Step 1: Write the next-plan queue**

Write `D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP\docs\next-plans.md`:

```md
# Next Plans Queue

## Plan A

Port the first trusted duct sizing workflow from Python into C# while validating parity against sample cases.

## Plan B

Implement grille sizing desktop workflow with the current recommendation behavior and free-area checks.

## Plan C

Implement ventilation and IAQ workflow with guided sanity checks and explanation panels.

## Explicit defer

- ESP migration
- Smoke workflow migration
- Psychrometric migration
- Revit plugin implementation
```

- [ ] **Step 2: Verify the repository state**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git status --short
```

Expected:

```text
?? docs/next-plans.md
```

- [ ] **Step 3: Commit the handoff queue**

Run:

```powershell
Set-Location D:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\02.ULTIMATE_HVAC_DESKTOP
git add docs/next-plans.md
git commit -m "docs: add phase 1 execution queue"
```

Expected:

```text
[main ...] docs: add phase 1 execution queue
```

---

## Self-Review

### Spec coverage

- Desktop-first C# direction: covered by Tasks 1 and 5
- Harness for disciplined agent work: covered by Task 2
- Reuse Python as reference baseline: covered by Tasks 2 and 4
- Exclude ESP in phase 1: covered by Tasks 2, 5, and 6
- Focus module families 1, 2, 4: covered by Tasks 2, 3, 4, and 5
- Revit-ready architecture boundaries: covered by Tasks 1, 3, and 5

### Placeholder scan

- No `TODO`, `TBD`, or “implement later” instructions appear inside task steps.
- Each code-writing step contains explicit file contents.
- Each verification step includes an exact command and expected output.

### Type consistency

- Contract names stay consistent between tests and implementation.
- Phase 1 module names remain `Duct`, `Grille`, and `Ventilation`.
- Python baseline path is defined exactly once through `PythonPaths.CalculatorRepoRoot`.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-06-18-desktop-foundation-harness-plan.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
