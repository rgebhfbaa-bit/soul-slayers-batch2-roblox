-- Soul Slayers — Antigravity Batch 2
-- Optional Roblox Studio R6 Integration Helper (run manually in Studio Command Bar after FBX/GLB import).
-- NOTE: This script has NOT been executed inside Roblox Studio by the generator. Test on a staging copy first!

local function setupSoulSlayersR6Model(model: Model)
    assert(model and model:IsA("Model"), "Expected a Roblox Model")

    local root = model:FindFirstChild("RootPart") or model:FindFirstChild("HumanoidRootPart")
    assert(root and root:IsA("BasePart"), "Missing RootPart / HumanoidRootPart")
    root.Name = "HumanoidRootPart"
    root.Transparency = 1
    root.CanCollide = true
    root.Anchored = false
    model.PrimaryPart = root

    local humanoid = model:FindFirstChildOfClass("Humanoid") or Instance.new("Humanoid")
    humanoid.RigType = Enum.HumanoidRigType.R6
    humanoid.Parent = model

    local animator = humanoid:FindFirstChildOfClass("Animator") or Instance.new("Animator")
    animator.Parent = humanoid

    local torso = model:FindFirstChild("Torso_mesh")
    local head = model:FindFirstChild("Head_mesh")
    local rArm = model:FindFirstChild("RightArm_mesh")
    local lArm = model:FindFirstChild("LeftArm_mesh")
    local rLeg = model:FindFirstChild("RightLeg_mesh")
    local lLeg = model:FindFirstChild("LeftLeg_mesh")

    local function ensureMotor(name: string, part0: BasePart?, part1: BasePart?)
        if not part0 or not part1 then return end
        local m = part0:FindFirstChild(name)
        if not m or not m:IsA("Motor6D") then
            m = Instance.new("Motor6D")
            m.Name = name
            m.Parent = part0
        end
        m.Part0 = part0
        m.Part1 = part1
        m.C0 = part0.CFrame:ToObjectSpace(part1.CFrame)
        m.C1 = CFrame.new()
        part1.Anchored = false
        part1.CanCollide = (part1 == torso or part1 == head)
    end

    ensureMotor("RootJoint", root, torso)
    ensureMotor("Neck", torso, head)
    ensureMotor("Right Shoulder", torso, rArm)
    ensureMotor("Left Shoulder", torso, lArm)
    ensureMotor("Right Hip", torso, rLeg)
    ensureMotor("Left Hip", torso, lLeg)

    print("[SoulSlayers R6] Configured R6 rig for: " .. model.Name .. " (test Motor6D pivots & animations before production use)")
end

return setupSoulSlayersR6Model
