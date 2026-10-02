-- Run in Maker client after Navigate completes; inspect normal logs afterwards.
local checked, missing, overwritten, unresolved = 0, 0, 0, 0
for _, binding in ipairs(_LocalizedUIBindingCatalogLogic:GetBindings()) do
    if binding.textMode == "STATIC" then
        local entity = _EntityService:GetEntityByPath(binding.uiPath)
        local renderer = nil
        if isvalid(entity) then
            renderer = entity.TextGUIRendererComponent or entity.TextComponent
        end
        if binding.textField == "Text" and isvalid(renderer) then
            checked += 1
            local raw = renderer.Text
            if raw ~= binding.localeKey and _LocalizationService:GetText(raw) == raw then
                overwritten += 1
                log("DE-LOCALE VERIFY_OVERWRITE path=" .. binding.uiPath .. " value=" .. raw)
            end
            if renderer:GetLocalizedText() == raw then
                unresolved += 1
                log("DE-LOCALE VERIFY_UNRESOLVED path=" .. binding.uiPath)
            end
        elseif binding.textField == "Text" then
            missing += 1
            log("DE-LOCALE VERIFY_MISSING path=" .. binding.uiPath)
        elseif binding.textField == "PlaceHolder" and isvalid(entity) then
            local input = entity.TextGUIRendererInputComponent or entity.TextInputComponent
            if isvalid(input) then
                checked += 1
                if input.PlaceHolder ~= binding.localeKey then
                    overwritten += 1
                    log("DE-LOCALE VERIFY_OVERWRITE path=" .. binding.uiPath .. " field=PlaceHolder")
                end
                if input:GetLocalizedPlaceHolder() == input.PlaceHolder then
                    unresolved += 1
                    log("DE-LOCALE VERIFY_UNRESOLVED path=" .. binding.uiPath .. " field=PlaceHolder")
                end
            else missing += 1 end
        end
    end
end
log("DE-LOCALE VERIFY_NATIVE checked=" .. checked .. " missing=" .. missing
    .. " overwritten=" .. overwritten .. " unresolved=" .. unresolved)
log("DE-LOCALE VERIFY_FORMAT value=" .. _PresentationCopyCatalogLogic:FormatLegacy("%s %.1f%%", {"Attack", 12.5}))
log("DE-LOCALE VERIFY_PARTICLE value=" .. _PresentationCopyCatalogLogic:FormatText("{0}{0:hpp:을|를}", {"사과"}))
local en = _LocalizationService:GetTranslatorForLocale("en")
log("DE-LOCALE VERIFY_PLURAL one=" .. en:GetTextFormat("ui.asset.native.9b499481917e", 1)
    .. " two=" .. en:GetTextFormat("ui.asset.native.9b499481917e", 2))
