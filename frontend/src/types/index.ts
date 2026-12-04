export type Role='student'|'admin'|'staff';
export type Complaint={id:string;ticket_number:string;user_id:string;title:string;description:string;category:string;priority:'Low'|'Medium'|'High';status:'Submitted'|'Assigned'|'In Progress'|'Resolved';department_id:string|null;department_name?:string;assigned_worker_id?:string|null;assigned_worker_name?:string|null;expected_completion_at?:string|null;location:string;image_url:string|null;ai_summary:string|null;created_at:string;is_anonymous?:boolean;resolution_verified?:boolean;duplicate_count?:number};
export type Analysis={category:string;priority:'Low'|'Medium'|'High';summary:string;department:string;recommended_action:string;confidence:number;needs_human_review:boolean;duplicate_candidates:string[]};
export type Profile={id:string;full_name:string;email:string;role:Role;department_id:string|null};
export type CommunityIssue={id:string;ticket_number:string;title:string;category:string;priority:'Low'|'Medium'|'High';status:'Submitted'|'Assigned'|'In Progress';department_id:string|null;department_name?:string;location:string;created_at:string;is_anonymous:boolean;support_count:number;affected_count:number;supported_by_me:boolean;created_by_me:boolean;duplicate_count?:number};

export type CampusPoint={id:string;name:string;location:string;active:boolean};
export type DuplicateSuggestion={primary:{id:string;ticket_number:string;title:string;category:string;status:string;location:string};candidate:{id:string;ticket_number:string;title:string;category:string;status:string;location:string}};

export type AssignmentWorker={id:string;full_name:string};
