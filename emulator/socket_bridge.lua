-- NES Evolution Lab
-- TCP communication bridge
local SCREENSHOT_PATH = [[E:\Siul\Documentos\Experimentos\NES-Neural-Lab\artifacts\latest_observation.png]]

local SOCKET_TIMEOUT_MS = 50

-- Configure socket receive timeout
comm.socketServerSetTimeout(SOCKET_TIMEOUT_MS)

console.writeline("[Bridge] Starting TCP bridge...")

-- Convert "Right,B" into a BizHawk button table
local function parse_buttons(buttons_string)
    local buttons = {}

    if buttons_string == "-" or buttons_string == "" then
        return buttons
    end

    for button in string.gmatch(buttons_string, "[^,]+") do
        buttons[button] = true
    end

    return buttons
end

-- Send a response to Python
local function send_response(message)
    comm.socketServerSend(message)

    if not comm.socketServerSuccessful() then
        console.writeline("[Bridge] Failed to send response.")
    end
end

-- waiting function
function wait(frames_to_wait)
    for i = 1, frames_to_wait do
        emu.frameadvance()
    end
end

-- Keep the emulator paused while waiting for Python
client.pause()
client.unpause()

console.writeline("[Bridge] Ready. Waiting for Python...")

while true do

    local request = comm.socketServerResponse()

    if request ~= nil and request ~= "" then

        console.writeline("[Bridge] Received: " .. request)

        if request == "PING" then

            send_response("PONG")

        elseif request == "QUIT" then

            send_response("BYE")
            client.pause()
            break

        else

            local command, sequence, frames, buttons_string = request:match("^(%w+)|(%d+)|(%d+)|(.+)$")

            if command == "STEP" then

                sequence = tonumber(sequence)
                frames = tonumber(frames)

                if frames < 1 or frames > 600 then
                    send_response("ERROR|invalid_frames")
                else

                    local buttons = parse_buttons(buttons_string)

                    -- Resume emulation
                    client.unpause()

                    -- Execute the requested action
                    for frame = 1, frames do
                        joypad.set(buttons, 1)
                        emu.frameadvance()
                    end

                    -- Pause after the action
                    client.pause()

                    -- Capture the resulting observation
                    client.screenshot(SCREENSHOT_PATH)

                    local response = string.format("OK|%d|%d|%s", sequence, emu.framecount(), SCREENSHOT_PATH)

                    send_response(response)

                end

            else

                send_response("ERROR|unknown_command")

            end

        end

    else

        -- Allow Lua to remain responsive while emulation is paused
        emu.yield()

    end

end

console.writeline("[Bridge] Stopped.")
