using System;
using System.Text.Json.Serialization;

namespace LabMonitoring.Client.Models
{
    public class ComputerRegisterRequest
    {
        [JsonPropertyName("computer_code")]
        public string ComputerCode { get; set; } = string.Empty;

        [JsonPropertyName("hostname")]
        public string Hostname { get; set; } = string.Empty;

        [JsonPropertyName("ip_address")]
        public string IpAddress { get; set; } = string.Empty;

        [JsonPropertyName("mac_address")]
        public string MacAddress { get; set; } = string.Empty;

        [JsonPropertyName("lab_code")]
        public string LabCode { get; set; } = "LAB-01";
    }

    public class ComputerRegisterResponse
    {
        [JsonPropertyName("success")]
        public bool Success { get; set; }

        [JsonPropertyName("registration_token")]
        public string RegistrationToken { get; set; } = string.Empty;

        [JsonPropertyName("computer_id")]
        public int ComputerId { get; set; }

        [JsonPropertyName("status")]
        public string Status { get; set; } = string.Empty;

        [JsonPropertyName("message")]
        public string Message { get; set; } = string.Empty;
    }

    public class StudentAuthRequest
    {
        [JsonPropertyName("student_id_number")]
        public string StudentIdNumber { get; set; } = string.Empty;

        [JsonPropertyName("pin")]
        public string Pin { get; set; } = string.Empty;

        [JsonPropertyName("computer_code")]
        public string ComputerCode { get; set; } = string.Empty;

        [JsonPropertyName("registration_token")]
        public string RegistrationToken { get; set; } = string.Empty;
    }

    public class StudentAuthResponse
    {
        [JsonPropertyName("success")]
        public bool Success { get; set; }

        [JsonPropertyName("message")]
        public string Message { get; set; } = string.Empty;

        [JsonPropertyName("session_token")]
        public string? SessionToken { get; set; }

        [JsonPropertyName("student_name")]
        public string? StudentName { get; set; }

        [JsonPropertyName("program_code")]
        public string? ProgramCode { get; set; }

        [JsonPropertyName("year_level")]
        public int? YearLevel { get; set; }
    }

    public class HeartbeatRequest
    {
        [JsonPropertyName("computer_code")]
        public string ComputerCode { get; set; } = string.Empty;

        [JsonPropertyName("registration_token")]
        public string RegistrationToken { get; set; } = string.Empty;

        [JsonPropertyName("session_token")]
        public string? SessionToken { get; set; }

        [JsonPropertyName("cpu_usage")]
        public float CpuUsage { get; set; }

        [JsonPropertyName("ram_usage")]
        public float RamUsage { get; set; }
    }

    public class HeartbeatResponse
    {
        [JsonPropertyName("acknowledged")]
        public bool Acknowledged { get; set; }

        [JsonPropertyName("server_time")]
        public DateTime ServerTime { get; set; }

        [JsonPropertyName("session_valid")]
        public bool SessionValid { get; set; }

        [JsonPropertyName("force_logout")]
        public bool ForceLogout { get; set; }

        [JsonPropertyName("message")]
        public string? Message { get; set; }
    }

    public class LogoutRequest
    {
        [JsonPropertyName("session_token")]
        public string SessionToken { get; set; } = string.Empty;

        [JsonPropertyName("reason")]
        public string Reason { get; set; } = "student_logout";
    }

    public class LogoutResponse
    {
        [JsonPropertyName("success")]
        public bool Success { get; set; }

        [JsonPropertyName("message")]
        public string Message { get; set; } = string.Empty;
    }
}
